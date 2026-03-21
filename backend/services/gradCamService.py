import numpy as np
import torch
import torch.nn.functional as F
import tempfile
import os
from services import storageService
def generateGradCam(model, patchTensor: torch.Tensor, targetClass: int = 1) -> np.ndarray:
  activations = {}
  gradients = {}
  targetLayer = None
  for name, module in model.named_modules():
    if isinstance(module, torch.nn.Conv3d):
      targetLayer = module
  if targetLayer is None:
    return np.zeros((64, 64, 64), dtype=np.float32)
  def forwardHook(module, input, output):
    activations["value"] = output.detach()
  def backwardHook(module, gradInput, gradOutput):
    gradients["value"] = gradOutput[0].detach()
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
  target.backward(retain_graph=True)
  fwdHandle.remove()
  bwdHandle.remove()
  if "value" not in activations or "value" not in gradients:
    return np.zeros((64, 64, 64), dtype=np.float32)
  acts = activations["value"]
  grads = gradients["value"]
  weights = grads.mean(dim=[2, 3, 4], keepdim=True)
  gradCam = (weights * acts).sum(dim=1, keepdim=True)
  gradCam = F.relu(gradCam)
  gradCam = F.interpolate(gradCam, size=(64, 64, 64), mode="trilinear", align_corners=False)
  gradCam = gradCam.squeeze().cpu().numpy()
  if gradCam.max() > 0:
    gradCam = gradCam / gradCam.max()
  return gradCam.astype(np.float32)
async def saveGradCamSlices(gradCamVolume: np.ndarray, plane: str, scanId: str, noduleId: int) -> str:
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.pyplot as plt
  import matplotlib.cm as cm
  if plane == "axial":
    sliceIdx = gradCamVolume.shape[0] // 2
    sliceData = gradCamVolume[sliceIdx, :, :]
  elif plane == "coronal":
    sliceIdx = gradCamVolume.shape[1] // 2
    sliceData = gradCamVolume[:, sliceIdx, :]
  else:
    sliceIdx = gradCamVolume.shape[2] // 2
    sliceData = gradCamVolume[:, :, sliceIdx]
  colormap = cm.hot
  rgbImage = colormap(sliceData)
  rgbImage = (rgbImage[:, :, :3] * 255).astype(np.uint8)
  tmpDir = tempfile.mkdtemp()
  filename = f"gradcam{scanId}{noduleId}{plane}.png"
  localPath = os.path.join(tmpDir, filename)
  plt.imsave(localPath, rgbImage)
  plt.close("all")
  storagePath = f"gradcam/{scanId}/{noduleId}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath