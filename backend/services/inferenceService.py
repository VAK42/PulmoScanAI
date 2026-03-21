import torch.nn.functional as F
import torch.nn as nn
import numpy as np
import torch
from torch.cuda.amp import autocast
from core.config import settings
detectorInstance = None
classifierInstance = None
def buildFeatureExtractor():
  from monai.networks.nets import resnet50
  backbone = resnet50(spatial_dims=3, n_input_channels=1, feed_forward=False)
  class Extractor(nn.Module):
    def __init__(self, backboneModule):
      super().__init__()
      self.backbone = backboneModule
      self.fpn = None
      self.out_channels = 256
    def forward(self, x):
      x = self.backbone.conv1(x)
      x = self.backbone.maxpool(x)
      x = self.backbone.layer1(x)
      return {"0": x}
  return Extractor(backbone)
class ConvBnRelu3d(nn.Module):
  def __init__(self, inCh, outCh, k=3, s=1, p=1):
    super().__init__()
    self.block = nn.Sequential(
      nn.Conv3d(inCh, outCh, k, s, p, bias=False),
      nn.BatchNorm3d(outCh),
      nn.ReLU(inplace=True),
    )
  def forward(self, x):
    return self.block(x)
class ResBlock3d(nn.Module):
  def __init__(self, ch):
    super().__init__()
    self.c1 = ConvBnRelu3d(ch, ch)
    self.c2 = nn.Sequential(
      nn.Conv3d(ch, ch, 3, 1, 1, bias=False),
      nn.BatchNorm3d(ch),
    )
    self.relu = nn.ReLU(inplace=True)
  def forward(self, x):
    return self.relu(self.c2(self.c1(x)) + x)
class NoduleRiskCNN(nn.Module):
  def __init__(self, numClasses=2):
    super().__init__()
    self.encoder = nn.Sequential(
      ConvBnRelu3d(1, 32, k=3, s=2, p=1),
      ResBlock3d(32),
      ConvBnRelu3d(32, 64, k=3, s=2, p=1),
      ResBlock3d(64),
      ResBlock3d(64),
      ConvBnRelu3d(64, 128, k=3, s=2, p=1),
      ResBlock3d(128),
      ResBlock3d(128),
      ConvBnRelu3d(128, 256, k=3, s=2, p=1),
      ResBlock3d(256),
    )
    self.pool = nn.AdaptiveAvgPool3d(1)
    self.head = nn.Sequential(
      nn.Flatten(),
      nn.Linear(256, 128),
      nn.ReLU(inplace=True),
      nn.Dropout(0.3),
      nn.Linear(128, numClasses),
    )
  def forward(self, x):
    x = self.encoder(x)
    x = self.pool(x)
    return self.head(x)
def loadModel():
  global detectorInstance, classifierInstance
  device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
  from monai.apps.detection.networks.retinanet_network import RetinaNet
  detector = RetinaNet(
    spatial_dims=3, num_classes=1, num_anchors=4,
    feature_extractor=buildFeatureExtractor(), size_divisible=32
  )
  try:
    detState = torch.load(settings.det_model_path, map_location=device, weights_only=False)
    if isinstance(detState, dict) and "state_dict" in detState:
      detector.load_state_dict(detState["state_dict"], strict=False)
    elif isinstance(detState, dict) and "model_state_dict" in detState:
      detector.load_state_dict(detState["model_state_dict"], strict=False)
    else:
      if "network" in detState:
        detector.load_state_dict(detState["network"], strict=False)
      else:
        detector.load_state_dict(detState, strict=False)
  except Exception:
    pass
  detector.to(device)
  detector.eval()
  classifier = NoduleRiskCNN(numClasses=2)
  try:
    clsState = torch.load(settings.cls_model_path, map_location=device, weights_only=False)
    classifier.load_state_dict(clsState, strict=False)
  except Exception:
    pass
  classifier.to(device)
  classifier.eval()
  detectorInstance = detector
  classifierInstance = classifier
  return {"detector": detector, "classifier": classifier}
def iou3d(b1, b2):
  ix1 = max(b1[0], b2[0])
  iy1 = max(b1[1], b2[1])
  iz1 = max(b1[2], b2[2])
  ix2 = min(b1[3], b2[3])
  iy2 = min(b1[4], b2[4])
  iz2 = min(b1[5], b2[5])
  inter = max(0, ix2 - ix1) * max(0, iy2 - iy1) * max(0, iz2 - iz1)
  v1 = (b1[3] - b1[0]) * (b1[4] - b1[1]) * (b1[5] - b1[2])
  v2 = (b2[3] - b2[0]) * (b2[4] - b2[1]) * (b2[5] - b2[2])
  union = v1 + v2 - inter
  return float(inter / union) if union > 0 else 0.0
def nms3d(boxes, scores, iouThresh=0.1):
  if boxes.numel() == 0:
    return torch.tensor([], dtype=torch.long)
  order = scores.argsort(descending=True)
  keep = []
  while order.numel() > 0:
    i = order[0].item()
    keep.append(i)
    if order.numel() == 1:
      break
    rest = order[1:]
    iouVals = torch.tensor([iou3d(boxes[i], boxes[j]) for j in rest], dtype=torch.float32)
    order = rest[iouVals <= iouThresh]
  return torch.tensor(keep, dtype=torch.long)
@torch.no_grad()
def runDetection(volumeNumpy: np.ndarray) -> list:
  global detectorInstance
  if detectorInstance is None:
    loadModel()
  device = next(detectorInstance.parameters()).device
  zSize, ySize, xSize = volumeNumpy.shape
  pX, pY, pZ = settings.det_patch_size_x, settings.det_patch_size_y, settings.det_patch_size_z
  strideX, strideY, strideZ = pX // 2, pY // 2, pZ // 2
  xs = list(range(0, max(xSize - pX, 0) + 1, strideX)) or [0]
  ys = list(range(0, max(ySize - pY, 0) + 1, strideY)) or [0]
  zs = list(range(0, max(zSize - pZ, 0) + 1, strideZ)) or [0]
  allBoxes = []
  allScores = []
  for ox in xs:
    for oy in ys:
      for oz in zs:
        ex = min(ox + pX, xSize)
        ey = min(oy + pY, ySize)
        ez = min(oz + pZ, zSize)
        patch = volumeNumpy[oz:ez, oy:ey, ox:ex]
        if patch.shape != (pZ, pY, pX):
          pad = np.zeros((pZ, pY, pX), dtype=np.float32)
          pad[:patch.shape[0], :patch.shape[1], :patch.shape[2]] = patch
          patch = pad
        t = torch.from_numpy(patch).float()
        t = t.permute(2, 1, 0).unsqueeze(0).unsqueeze(0).to(device)
        with autocast(enabled=True):
          try:
            if hasattr(detectorInstance, "network"):
              pred = detectorInstance.network({"image": t})
            else:
              pred = detectorInstance(t)
            if isinstance(pred, dict):
              boxes = pred.get("box", pred.get("boxes", torch.zeros(0, 6)))
              scores = pred.get("label_scores", pred.get("scores", torch.zeros(0)))
            elif isinstance(pred, list) and len(pred) > 0 and isinstance(pred[0], dict):
              boxes = pred[0].get("box", pred[0].get("boxes", torch.zeros(0, 6)))
              scores = pred[0].get("label_scores", pred[0].get("scores", torch.zeros(0)))
            else:
              boxes = torch.zeros(0, 6)
              scores = torch.zeros(0)
          except Exception:
            boxes = torch.zeros(0, 6)
            scores = torch.zeros(0)
        boxesCpu = boxes.cpu().numpy()
        scoresCpu = scores.cpu().numpy()
        for box, score in zip(boxesCpu, scoresCpu):
          gx1 = box[0] + ox
          gy1 = box[1] + oy
          gz1 = box[2] + oz
          gx2 = box[3] + ox
          gy2 = box[4] + oy
          gz2 = box[5] + oz
          allBoxes.append([gx1, gy1, gz1, gx2, gy2, gz2])
          allScores.append(float(score))
  detections = []
  if allBoxes:
    boxesT = torch.tensor(allBoxes, dtype=torch.float32)
    scoresT = torch.tensor(allScores, dtype=torch.float32)
    keep = nms3d(boxesT, scoresT, iouThresh=settings.det_nms_thr)
    finalBoxes = boxesT[keep].numpy().tolist()
    finalScores = scoresT[keep].numpy().tolist()
    for b, s in zip(finalBoxes, finalScores):
      detections.append({
        "bbox": b,
        "detectionScore": s
      })
  return detections
@torch.no_grad()
def runClassifier(patchNumpy: np.ndarray) -> tuple:
  global classifierInstance
  if classifierInstance is None:
    loadModel()
  device = next(classifierInstance.parameters()).device
  tensor = torch.from_numpy(patchNumpy).float().unsqueeze(0).unsqueeze(0).to(device)
  with autocast(enabled=True):
    try:
      logit = classifierInstance(tensor)
      probMalignant = F.softmax(logit, dim=1)[0, 1].item()
    except Exception:
      probMalignant = 0.5
  riskLabel = "malignant" if probMalignant >= 0.5 else "benign"
  return probMalignant, riskLabel