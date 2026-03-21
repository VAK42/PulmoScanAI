import numpy as np
import torch
from core.config import settings
modelInstance = None
def loadModel():
  global modelInstance
  from monai.apps.detection.networks.retinanet_detector import RetinaNetDetector
  from monai.apps.detection.networks.retinanet_network import RetinaNet
  model = RetinaNet(
    spatial_dims=3,
    num_classes=1,
    num_anchors=4,
    feature_extractor=_buildFeatureExtractor(),
    size_divisible=32
  )
  checkpoint = torch.load(settings.model_path, map_location="cpu", weights_only=False)
  if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
    model.load_state_dict(checkpoint["state_dict"], strict=False)
  elif isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
    model.load_state_dict(checkpoint["model_state_dict"], strict=False)
  else:
    try:
      model.load_state_dict(checkpoint, strict=False)
    except Exception:
      pass
  model.eval()
  modelInstance = model
  return model
def _buildFeatureExtractor():
  from monai.networks.nets import resnet50
  backbone = resnet50(spatial_dims=3, n_input_channels=1, feed_forward=False)
  import torch.nn as nn
  class Extractor(nn.Module):
    def __init__(self, backbone):
      super().__init__()
      self.backbone = backbone
      self.fpn = None
      self.out_channels = 256
    def forward(self, x):
      x = self.backbone.conv1(x)
      x = self.backbone.maxpool(x)
      x = self.backbone.layer1(x)
      return {"0": x}
  return Extractor(backbone)
def runDetection(volumeNumpy: np.ndarray) -> list:
  global modelInstance
  if modelInstance is None:
    loadModel()
  tensor = torch.from_numpy(volumeNumpy).float().unsqueeze(0).unsqueeze(0)
  import torch.nn.functional as F
  tensor = F.interpolate(tensor, size=(16, 64, 64), mode="trilinear", align_corners=False)
  detections = []
  with torch.no_grad():
    try:
      output = modelInstance(tensor)
      if isinstance(output, dict):
        boxes = output.get("box", output.get("boxes", []))
        scores = output.get("label_scores", output.get("scores", []))
      elif isinstance(output, (list, tuple)) and len(output) > 0 and isinstance(output[0], dict):
        boxes = output[0].get("boxes", [])
        scores = output[0].get("scores", [])
      elif isinstance(output, (list, tuple)) and len(output) >= 2:
        boxes = output[0]
        scores = output[1]
      else:
        boxes = []
        scores = []
    except Exception as e:
      print(f"[Debug] modelInstance Raised Exception: {e}")
      boxes = []
      scores = []
      if hasattr(boxes, "cpu"):
        boxes = boxes.cpu().numpy()
      if hasattr(scores, "cpu"):
        scores = scores.cpu().numpy()
      if len(boxes) > 0 and len(scores) > 0:
        from torchvision.ops import nms
        if hasattr(boxes, "__len__") and len(boxes) > 0:
          boxesTensor = torch.tensor(boxes).float()
          if boxesTensor.dim() == 2 and boxesTensor.shape[1] >= 6:
            boxesTensor2d = boxesTensor[:, [0, 1, 3, 4]]
            scoresTensor = torch.tensor(scores).float()
            if scoresTensor.dim() > 1:
              scoresTensor = scoresTensor.max(dim=1).values
            keepIdx = nms(boxesTensor2d, scoresTensor, 0.3)
            for idx in keepIdx:
              i = idx.item()
              det = {
                "bbox": boxes[i].tolist() if hasattr(boxes[i], "tolist") else list(boxes[i]),
                "detectionScore": float(scoresTensor[i].item())
              }
              detections.append(det)
    except Exception:
      output = modelInstance(tensor)
      if isinstance(output, dict):
        boxes = output.get("box", output.get("boxes", []))
        scores = output.get("label_scores", output.get("scores", []))
      elif isinstance(output, (list, tuple)) and len(output) >= 2:
        boxes = output[0]
        scores = output[1]
      else:
        return detections
      if hasattr(boxes, "cpu"):
        boxes = boxes.cpu().numpy()
      if hasattr(scores, "cpu"):
        scores = scores.cpu().numpy()
      for i in range(len(boxes)):
        score = float(scores[i]) if np.isscalar(scores[i]) else float(scores[i].max())
        det = {
          "bbox": boxes[i].tolist() if hasattr(boxes[i], "tolist") else list(boxes[i]),
          "detectionScore": score
        }
        detections.append(det)
  return detections
def runClassifier(patchNumpy: np.ndarray) -> tuple:
  global modelInstance
  if modelInstance is None:
    loadModel()
  tensor = torch.from_numpy(patchNumpy).float().unsqueeze(0).unsqueeze(0)
  with torch.no_grad():
    try:
      if hasattr(modelInstance, "classification_head"):
        features = modelInstance.feature_extractor(tensor)
        if isinstance(features, dict):
          feat = list(features.values())[-1]
        else:
          feat = features[-1] if isinstance(features, (list, tuple)) else features
        logits = modelInstance.classification_head(feat)
      else:
        logits = modelInstance(tensor)
        if isinstance(logits, dict):
          logits = logits.get("label_scores", logits.get("scores", torch.tensor([[0.5, 0.5]])))
        elif isinstance(logits, (list, tuple)):
          logits = logits[-1]
      if hasattr(logits, "softmax"):
        probs = torch.softmax(logits, dim=-1)
        if probs.dim() > 1 and probs.shape[-1] >= 2:
          riskScore = float(probs[0, 1].item())
        else:
          riskScore = float(probs.mean().item())
      else:
        riskScore = 0.5
    except Exception:
      riskScore = 0.5
  riskLabel = "malignant" if riskScore > 0.5 else "benign"
  return riskScore, riskLabel