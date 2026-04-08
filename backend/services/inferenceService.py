import torch.nn.functional as F
import torch.nn as nn
import numpy as np
import torch
from monai.apps.detection.networks.retinanet_network import resnet_fpn_feature_extractor
from monai.apps.detection.utils.anchor_utils import AnchorGeneratorWithAnchorShape
from monai.apps.detection.networks.retinanet_detector import RetinaNetDetector
from monai.apps.detection.networks.retinanet_network import RetinaNet
from monai.networks.nets import resnet50
from core.config import settings
efficientnetLabels = {0: "cancer", 1: "benign", 2: "infection", 3: "normal"}
detectorInstance = None
classifierInstance = None
efficientnetInstance = None
yoloInstance = None
def buildDetector():
  backbone = resnet50(
    pretrained=False,
    n_input_channels=1,
    conv1_t_stride=[2, 2, 2],
    conv1_t_size=[7, 7, 7],
    feed_forward=False,
  )
  feature_extractor = resnet_fpn_feature_extractor(
    backbone=backbone,
    spatial_dims=3,
    pretrained_backbone=False,
    returned_layers=[1, 2, 3],
    trainable_backbone_layers=5,
  )
  anchor_generator = AnchorGeneratorWithAnchorShape(
    feature_map_scales=[1, 2, 4, 8],
    base_anchor_shapes=[[4,4,4],[6,6,6],[10,10,10],[14,14,14]],
  )
  num_anchors = anchor_generator.num_anchors_per_location()[0]
  retinanet = RetinaNet(
    spatial_dims=3,
    num_classes=1,
    num_anchors=num_anchors,
    feature_extractor=feature_extractor,
    size_divisible=32,
  )
  detector = RetinaNetDetector(
    network=retinanet,
    anchor_generator=anchor_generator,
    debug=False,
  )
  detector.set_regular_matcher(
    fg_iou_thresh=0.3,
    bg_iou_thresh=0.1,
  )
  detector.set_box_selector_parameters(
    score_thresh=0.05,
    topk_candidates_per_level=300,
    nms_thresh=0.1,
    detections_per_img=300,
  )
  return detector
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
class EfficientNetWithHead(nn.Module):
  def __init__(self, backbone, featDim: int, numClasses: int = 4, dropout: float = 0.3):
    super().__init__()
    self.backbone = backbone
    self.dropout = nn.Dropout(dropout)
    self.classifier = nn.Linear(featDim, numClasses)
  def forward(self, x):
    features = self.backbone(x)
    features = self.dropout(features)
    return self.classifier(features)
def loadModel():
  global detectorInstance, classifierInstance
  device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
  detector = buildDetector()
  try:
    detState = torch.load(settings.det_model_path, map_location=device, weights_only=False)
    if isinstance(detState, dict) and "state_dict" in detState:
      detector.network.load_state_dict(detState["state_dict"], strict=False)
    elif isinstance(detState, dict) and "model_state_dict" in detState:
      detector.network.load_state_dict(detState["model_state_dict"], strict=False)
    elif isinstance(detState, dict) and "network" in detState:
      detector.network.load_state_dict(detState["network"], strict=False)
    elif isinstance(detState, dict) and "model" in detState:
      detector.network.load_state_dict(detState["model"], strict=False)
    else:
      detector.network.load_state_dict(detState, strict=False)
  except Exception as e:
    print(f"Error Loading Detector Weights: {e}")
  detector.to(device)
  detector.eval()
  classifier = NoduleRiskCNN(numClasses=2)
  try:
    clsState = torch.load(settings.cls_model_path, map_location=device, weights_only=False)
    if isinstance(clsState, dict) and "model_state" in clsState:
      classifier.load_state_dict(clsState["model_state"], strict=False)
    elif isinstance(clsState, dict) and "model_state_dict" in clsState:
      classifier.load_state_dict(clsState["model_state_dict"], strict=False)
    else:
      classifier.load_state_dict(clsState, strict=False)
  except Exception as e:
    print(f"Error Loading Classifier Weights: {e}")
  classifier.to(device)
  classifier.eval()
  detectorInstance = detector
  classifierInstance = classifier
  return {"detector": detector, "classifier": classifier}
def loadEfficientNet():
  global efficientnetInstance
  device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
  try:
    import timm
    backbone = timm.create_model("efficientnet_b4", pretrained=False, num_classes=0, drop_rate=0.3)
    featDim = backbone.num_features
    model = EfficientNetWithHead(backbone, featDim, numClasses=4, dropout=0.3)
    ckpt = torch.load(settings.eft_model_path, map_location=device, weights_only=False)
    if isinstance(ckpt, dict) and "model_state" in ckpt:
      model.load_state_dict(ckpt["model_state"], strict=False)
    elif isinstance(ckpt, dict) and "model_state_dict" in ckpt:
      model.load_state_dict(ckpt["model_state_dict"], strict=False)
    else:
      model.load_state_dict(ckpt, strict=False)
    model.to(device)
    model.eval()
    efficientnetInstance = model
  except Exception as e:
    print(f"Error Loading EfficientNet Weights: {e}")
    efficientnetInstance = None
  return efficientnetInstance
def loadYOLO():
  global yoloInstance
  yoloPath = getattr(settings, "yolo_model_path", "")
  if not yoloPath:
    print("YOLOv8: Model Path Not Set!")
    return None
  try:
    from ultralytics import YOLO
    yoloInstance = YOLO(yoloPath)
    print(f"YOLOv8 Loaded OK: {yoloPath}")
  except Exception as e:
    print(f"Error Loading YOLOv8: {e}")
    yoloInstance = None
  return yoloInstance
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
  totalPatches = len(xs) * len(ys) * len(zs)
  patchIdx = 0
  for ox in xs:
    for oy in ys:
      for oz in zs:
        patchIdx += 1
        if patchIdx % 10 == 0 or patchIdx == totalPatches:
          print(f"... Processing Patch {patchIdx}/{totalPatches} ...", flush=True)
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
        isCuda = torch.cuda.is_available()
        with torch.amp.autocast(device_type="cuda" if isCuda else "cpu", enabled=isCuda):
          try:
            pred = detectorInstance([t[0]])
            if isinstance(pred, dict):
              boxes = pred.get("box", pred.get("boxes", torch.zeros(0, 6)))
              scores = pred.get("labels_scores", pred.get("label_scores", pred.get("scores", torch.zeros(0))))
            elif isinstance(pred, list) and len(pred) > 0 and isinstance(pred[0], dict):
              boxes = pred[0].get("box", pred[0].get("boxes", torch.zeros(0, 6)))
              scores = pred[0].get("labels_scores", pred[0].get("label_scores", pred[0].get("scores", torch.zeros(0))))
            else:
              boxes = torch.zeros(0, 6)
              scores = torch.zeros(0)
          except Exception as e:
            print(f"Inference Err: {e}")
            boxes = torch.zeros(0, 6)
            scores = torch.zeros(0)
        boxesCpu = boxes.cpu().numpy()
        scoresCpu = scores.cpu().numpy()
        for box, score in zip(boxesCpu, scoresCpu):
          if float(score) < settings.det_score_threshold:
            continue
          gx1 = box[0] + ox
          gy1 = box[1] + oy
          gz1 = box[2] + oz
          gx2 = box[3] + ox
          gy2 = box[4] + oy
          gz2 = box[5] + oz
          allBoxes.append([gx1, gy1, gz1, gx2, gy2, gz2])
          allScores.append(float(score))
  print(f"... Total Candidates Before Nms: {len(allBoxes)} ...", flush=True)
  detections = []
  dims = {"depth": zSize, "height": ySize, "width": xSize}
  if allBoxes:
    boxesT = torch.tensor(allBoxes, dtype=torch.float32)
    scoresT = torch.tensor(allScores, dtype=torch.float32)
    topK = min(settings.det_pre_nms_top_k, scoresT.numel())
    topScores, topIdx = scoresT.topk(topK)
    boxesT = boxesT[topIdx]
    scoresT = topScores
    keep = nms3d(boxesT, scoresT, iouThresh=settings.det_nms_thr)
    finalBoxes = boxesT[keep].numpy().tolist()
    finalScores = scoresT[keep].numpy().tolist()
    print(f"... After Nms: {len(finalBoxes)} Detections ...", flush=True)
    for b, s in zip(finalBoxes, finalScores):
      if float(s) < settings.det_score_threshold:
        continue
      detections.append({"bbox": b, "detectionScore": s})
  return detections, dims
@torch.no_grad()
def runYOLODetection(sliceRgb: np.ndarray) -> list:
  global yoloInstance
  if yoloInstance is None:
    loadYOLO()
  if yoloInstance is None:
    return []
  H, W = sliceRgb.shape[:2]
  try:
    rawResults = yoloInstance.predict(
      source=sliceRgb,
      conf=0.001,
      iou=0.1,
      imgsz=settings.yolo_imgsz,
      verbose=False,
    )
    rawBoxes = rawResults[0].boxes
    if rawBoxes is None or len(rawBoxes) == 0:
      print(f"Input Shape: {sliceRgb.shape} | Dtype: {sliceRgb.dtype} | Min: {sliceRgb.min()} | Max: {sliceRgb.max()}")
    else:
      rawScores = sorted([float(b.conf[0]) for b in rawBoxes], reverse=True)
      print(f"{len(rawBoxes)} Boxes | Top Scores: {rawScores[:10]}")
      print(f"Applying User Conf Threshold: {settings.yolo_conf} — Will Keep {sum(1 for s in rawScores if s >= settings.yolo_conf)} Boxes")
    results = yoloInstance.predict(
      source=sliceRgb,
      conf=settings.yolo_conf,
      iou=settings.yolo_iou,
      imgsz=settings.yolo_imgsz,
      verbose=False,
    )
    boxes = results[0].boxes
    if boxes is None or len(boxes) == 0:
      return []
    scale_x = W / settings.yolo_imgsz
    scale_y = H / settings.yolo_imgsz
    detections = []
    for box in boxes:
      x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
      conf_score = float(box.conf[0])
      x1 = int(x1 * scale_x)
      y1 = int(y1 * scale_y)
      x2 = int(x2 * scale_x)
      y2 = int(y2 * scale_y)
      detections.append({
        "bbox2d": [x1, y1, x2, y2],
        "cx": (x1 + x2) // 2,
        "cy": (y1 + y2) // 2,
        "width_px": x2 - x1,
        "height_px": y2 - y1,
        "detectionScore": round(conf_score, 4),
      })
    detections.sort(key=lambda d: d["detectionScore"], reverse=True)
    return detections
  except Exception as e:
    print(f"YOLOv8 Error: {e}")
    return []
@torch.no_grad()
def runClassifier(patchNumpy: np.ndarray) -> tuple:
  global classifierInstance
  if classifierInstance is None:
    loadModel()
  device = next(classifierInstance.parameters()).device
  tensor = torch.from_numpy(patchNumpy).float().unsqueeze(0).unsqueeze(0).to(device)
  isCuda = torch.cuda.is_available()
  with torch.amp.autocast(device_type="cuda" if isCuda else "cpu", enabled=isCuda):
    try:
      logit = classifierInstance(tensor)
      probMalignant = F.softmax(logit / 2.0, dim=1)[0, 1].item()
    except Exception:
      probMalignant = 0.5
  riskLabel = "malignant" if probMalignant >= settings.cls_score_threshold else "benign"
  return probMalignant, riskLabel
@torch.no_grad()
def runEfficientNet(sliceRgb: np.ndarray) -> dict:
  global efficientnetInstance
  if efficientnetInstance is None:
    loadEfficientNet()
  if efficientnetInstance is None:
    return {"label": "normal", "probabilities": {"cancer": 0.0, "benign": 0.0, "infection": 0.0, "normal": 1.0}}
  device = next(efficientnetInstance.parameters()).device
  mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
  std = np.array([0.5, 0.5, 0.5], dtype=np.float32)
  imgF = sliceRgb.astype(np.float32) / 255.0
  imgNorm = (imgF - mean) / std
  tensor = torch.from_numpy(imgNorm.transpose(2, 0, 1)).float().unsqueeze(0).to(device)
  try:
    logit = efficientnetInstance(tensor)
    probs = F.softmax(logit, dim=1)[0].cpu().numpy()
  except Exception:
    probs = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)
  predIdx = int(probs.argmax())
  return {
    "label": efficientnetLabels[predIdx],
    "probabilities": {
      "cancer": float(probs[0]),
      "benign": float(probs[1]),
      "infection": float(probs[2]),
      "normal": float(probs[3]),
    }
  }

def unloadDetector():
  global detectorInstance, classifierInstance
  del detectorInstance, classifierInstance
  detectorInstance = None
  classifierInstance = None
  if torch.cuda.is_available():
    torch.cuda.empty_cache()
  print("3D models unloaded")