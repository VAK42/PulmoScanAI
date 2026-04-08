import torch.nn.functional as F
import numpy as np
import tempfile
import torch
import os
from services import storageService
from core.config import settings


def generateGradCam(model, patchTensor: torch.Tensor, targetClass: int = 1) -> np.ndarray:
  activations = {}
  gradients = {}
  targetLayer = None
  is3d = False
  for name, module in model.named_modules():
    if isinstance(module, torch.nn.Conv3d):
      targetLayer = module
      is3d = True
  for name, module in model.named_modules():
    if "conv_head" in name and isinstance(module, torch.nn.Conv2d):
      targetLayer = module
      is3d = False
      break
  if targetLayer is None:
    for name, module in model.named_modules():
      if isinstance(module, torch.nn.Conv2d):
        targetLayer = module
        is3d = False
  if targetLayer is None:
    return np.zeros((64, 64, 64) if is3d else (224, 224), dtype=np.float32)

  def forwardHook(module, input, output):
    activations["value"] = output.detach()

  def backwardHook(module, gradInput, gradOutput):
    gradients["value"] = gradOutput[0].detach()

  with torch.enable_grad():
    for p in model.parameters():
      p.requires_grad_(True)
    fwdHandle = targetLayer.register_forward_hook(forwardHook)
    bwdHandle = targetLayer.register_full_backward_hook(backwardHook)
    model.zero_grad()
    output = model(patchTensor)
    if isinstance(output, dict):
      scores = output.get("label_scores", output.get("scores", None))
      if scores is not None and scores.dim() > 1:
        target = scores[0, targetClass] if scores.shape[-1] > targetClass else scores.mean()
      else:
        target = scores.mean() if scores is not None else torch.tensor(0.0)
    elif isinstance(output, (list, tuple)):
      target = output[-1].mean()
    else:
      if output.dim() > 1 and output.shape[-1] > targetClass:
        target = output[0, targetClass]
      else:
        target = output.mean()
    torch.set_grad_enabled(True)
    target.backward(retain_graph=True)
    fwdHandle.remove()
    bwdHandle.remove()

  if "value" not in activations or "value" not in gradients:
    return np.zeros((64, 64, 64) if is3d else (224, 224), dtype=np.float32)

  acts = activations["value"]
  grads = gradients["value"]
  weights = grads.mean(dim=list(range(2, grads.dim())), keepdim=True)
  gradCam = (weights * acts).sum(dim=1, keepdim=True)
  gradCam = F.relu(gradCam)
  gradCam = F.interpolate(gradCam, size=(64, 64, 64) if is3d else (224, 224), mode="trilinear" if is3d else "bilinear", align_corners=False)
  gradCam = gradCam.squeeze().cpu().numpy()
  gradCam = gradCam / (gradCam.max() + 1e-8)
  gradCam = np.power(gradCam, 0.8)
  res = gradCam.astype(np.float32)
  if torch.cuda.is_available():
    torch.cuda.empty_cache()
  return res


async def saveGradCamSlices(gradCamVolume: np.ndarray, plane: str, scanId: str, noduleId: int, baseSlice: np.ndarray = None) -> str:
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.cm as cm
  import cv2
  if plane == "axial":
    sliceIdx = gradCamVolume.shape[0] // 2
    sliceData = gradCamVolume[sliceIdx, :, :]
    origSlice = baseSlice[sliceIdx, :, :] if baseSlice is not None else None
  elif plane == "coronal":
    sliceIdx = gradCamVolume.shape[1] // 2
    sliceData = gradCamVolume[:, sliceIdx, :]
    origSlice = baseSlice[:, sliceIdx, :] if baseSlice is not None else None
  else:
    sliceIdx = gradCamVolume.shape[2] // 2
    sliceData = gradCamVolume[:, :, sliceIdx]
    origSlice = baseSlice[:, :, sliceIdx] if baseSlice is not None else None

  heatmap = cm.jet(sliceData)[:, :, :3]
  if origSlice is not None:
    gray = (origSlice * 255).astype(np.uint8)
    grayRgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB).astype(np.float32) / 255.0
    combined = cv2.addWeighted(grayRgb, 0.6, heatmap.astype(np.float32), 0.4, 0)
    rgbImage = (combined * 255).astype(np.uint8)
  else:
    rgbImage = (heatmap * 255).astype(np.uint8)

  tmpDir = tempfile.mkdtemp()
  filename = f"gradcam{scanId}{noduleId}{plane}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(rgbImage, cv2.COLOR_RGB2BGR))
  storagePath = f"gradcam/{scanId}/{noduleId}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


async def saveOriginalSlice2D(originalSliceRgb: np.ndarray, scanId: str, suffix: str = "") -> str:
  import cv2
  tmpDir = tempfile.mkdtemp()
  filename = f"original2d{scanId}{suffix}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(originalSliceRgb, cv2.COLOR_RGB2BGR))
  storagePath = f"gradcam/{scanId}/2d/original/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


async def saveStructuralHighlight2D(originalSliceRgb: np.ndarray, scanId: str, suffix: str = "") -> str:
  import cv2
  import numpy as np
  gray = cv2.cvtColor(originalSliceRgb, cv2.COLOR_RGB2GRAY)
  gradX = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
  gradY = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
  mag = cv2.magnitude(gradX, gradY)
  mag = cv2.normalize(mag, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
  structural = cv2.applyColorMap(mag, cv2.COLORMAP_BONE)
  tmpDir = tempfile.mkdtemp()
  filename = f"structural2d{scanId}{suffix}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(structural, cv2.COLOR_RGB2BGR))
  storagePath = f"gradcam/{scanId}/2d/structural/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


async def saveCircledNodules2D(gradCamMap: np.ndarray, originalSliceRgb: np.ndarray, scanId: str, threshold: float = 0.55, suffix: str = "") -> tuple[str, int]:
  import cv2
  import numpy as np
  highlight = originalSliceRgb.copy()
  mask = (gradCamMap > threshold).astype(np.uint8) * 255
  contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
  circle_count = 0
  for cnt in contours:
    (x, y), radius = cv2.minEnclosingCircle(cnt)
    center = (int(x), int(y))
    radius = int(radius)
    area = cv2.contourArea(cnt)
    if radius > settings.cls_circle_min_radius and area > settings.cls_circle_min_area:
      cv2.circle(highlight, center, radius + 2, (0, 255, 255), 1)
      cv2.circle(highlight, center, 1, (0, 255, 255), -1)
      circle_count += 1
  tmpDir = tempfile.mkdtemp()
  filename = f"circled2d{scanId}{suffix}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(highlight, cv2.COLOR_RGB2BGR))
  storagePath = f"gradcam/{scanId}/2d/circled/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath, circle_count


async def saveGradCam2D(gradCamMap: np.ndarray, originalSliceRgb: np.ndarray, scanId: str, suffix: str = "") -> str:
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.cm as cm
  import cv2
  origH, origW = originalSliceRgb.shape[:2]
  heatmap = cm.jet(gradCamMap)[:, :, :3]
  heatmap = cv2.resize(heatmap.astype(np.float32), (origW, origH))
  origF = originalSliceRgb.astype(np.float32) / 255.0
  combined = cv2.addWeighted(origF, 0.4, heatmap, 0.6, 0)
  rgbImage = (combined * 255).astype(np.uint8)
  tmpDir = tempfile.mkdtemp()
  filename = f"gradcam2d{scanId}{suffix}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(rgbImage, cv2.COLOR_RGB2BGR))
  storagePath = f"gradcam/{scanId}/2d/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


async def saveBinaryVolume(volume: np.ndarray, scanId: str, noduleId: int, folder: str = "raw") -> str:
  import tempfile
  import os
  tmpDir = tempfile.mkdtemp()
  filename = f"{folder}{scanId}{noduleId}.bin"
  localPath = os.path.join(tmpDir, filename)
  volume.astype(np.float32).tofile(localPath)
  storagePath = f"volumetric/{scanId}/{noduleId}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


# ============================================================
# YOLO Detection Images (MỚI)
# ============================================================

async def saveYoloDetectionImage(
  sliceRgb: np.ndarray,
  detections: list,
  scanId: str,
  suffix: str = "",
  highlight_idx: int = None,
) -> str:
  """
  Vẽ tất cả bounding box YOLO lên ảnh slice gốc.
  - Màu cyan cho tất cả box, đỏ cho nodule được highlight_idx
  - Hiển thị detectionScore + index trên mỗi box
  """
  import cv2
  img = sliceRgb.copy()

  for i, det in enumerate(detections):
    x1, y1, x2, y2 = [int(v) for v in det["bbox2d"]]
    score = det.get("detectionScore", 0.0)
    is_highlight = (highlight_idx is not None and i == highlight_idx)
    color = (0, 0, 255) if is_highlight else (0, 255, 255)  # BGR: đỏ / cyan
    thickness = 2 if is_highlight else 1

    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

    label = f"#{i} {score:.2f}"
    label_y = max(y1 - 6, 12)
    cv2.putText(img, label, (x1, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

  tmpDir = tempfile.mkdtemp()
  filename = f"yolo_det_{scanId}{suffix}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
  storagePath = f"yolo/{scanId}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


async def saveYoloNoduleCrop(
  sliceRgb: np.ndarray,
  bbox2d: list,
  scanId: str,
  noduleIdx: int,
) -> str:
  """
  Cắt crop của từng nodule YOLO (có padding + vẽ bbox highlight).
  Dùng để frontend hiển thị ảnh từng nodule riêng bên cạnh GradCAM.
  """
  import cv2
  x1, y1, x2, y2 = [int(v) for v in bbox2d]
  pad = 16
  H, W = sliceRgb.shape[:2]
  px1, py1 = max(0, x1 - pad), max(0, y1 - pad)
  px2, py2 = min(W, x2 + pad), min(H, y2 + pad)

  crop = sliceRgb[py1:py2, px1:px2].copy()

  # Vẽ box trong crop (tọa độ tương đối)
  rx1, ry1 = x1 - px1, y1 - py1
  rx2, ry2 = x2 - px1, y2 - py1
  cv2.rectangle(crop, (rx1, ry1), (rx2, ry2), (0, 255, 255), 1)

  tmpDir = tempfile.mkdtemp()
  filename = f"yolo_crop_{scanId}_n{noduleIdx}.png"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
  storagePath = f"yolo/{scanId}/crops/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath
