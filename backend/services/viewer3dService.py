import numpy as np
import tempfile
import os
from services import storageService
def generateLungMesh(volumeNumpy: np.ndarray, step_size: int = 4) -> tuple:
  from skimage import measure
  lungMask = _segmentLungMask(volumeNumpy)
  verts, faces, _, _ = measure.marching_cubes(lungMask, level=0.5, step_size=step_size, allow_degenerate=False)
  vertsXyz = verts[:, [2, 1, 0]]
  return vertsXyz, faces, lungMask
def _segmentLungMask(volumeNumpy: np.ndarray, spacingMm: float = 1.0, dilationMm: float = 3.0) -> np.ndarray:
  from scipy import ndimage
  Z, Y, X = volumeNumpy.shape
  bodyBinary = (volumeNumpy > 0.10).astype(np.uint8)
  struct = ndimage.generate_binary_structure(3, 2)
  bodyBinary = ndimage.binary_closing(bodyBinary, structure=struct, iterations=5).astype(np.uint8)
  labeledBody, nBody = ndimage.label(bodyBinary)
  if nBody == 0:
    return np.ones((Z, Y, X), dtype=np.float32)
  sizes = ndimage.sum(bodyBinary, labeledBody, range(1, nBody + 1))
  bodyLabel = int(np.argmax(sizes)) + 1
  bodyMask = (labeledBody == bodyLabel).astype(np.uint8)
  lungAir = ((volumeNumpy < 0.36) & (bodyMask == 1)).astype(np.uint8)
  for z in range(Z):
    lungAir[z] = ndimage.binary_fill_holes(lungAir[z]).astype(np.uint8)
  struct6 = ndimage.generate_binary_structure(3, 1)
  labeledLung, nLung = ndimage.label(lungAir, structure=struct6)
  if nLung == 0:
    return bodyMask.astype(np.float32)
  sizesLung = ndimage.sum(lungAir, labeledLung, range(1, nLung + 1))
  topLabels = np.argsort(sizesLung)[::-1][:3] + 1
  mask = np.zeros((Z, Y, X), dtype=np.uint8)
  kept = 0
  for lid in topLabels:
    volCc = sizesLung[lid - 1] * spacingMm ** 3 / 1000
    if volCc > 200:
      mask[labeledLung == lid] = 1
      kept += 1
    if kept >= 2:
      break
  if kept == 0:
    return bodyMask.astype(np.float32)
  mask = ndimage.binary_closing(mask, structure=struct, iterations=5).astype(np.uint8)
  mask = ndimage.binary_fill_holes(mask).astype(np.uint8)
  dil = int(dilationMm / spacingMm)
  mask = ndimage.binary_dilation(mask, structure=struct, iterations=dil).astype(np.float32)
  return mask
def buildObjString(vertsXyz: np.ndarray, faces: np.ndarray) -> str:
  lines = []
  for v in vertsXyz:
    lines.append(f"v {v[0]:.2f} {v[1]:.2f} {v[2]:.2f}")
  for face in faces:
    lines.append(f"f {face[0]+1} {face[1]+1} {face[2]+1}")
  return "\n".join(lines)
async def saveObjMesh(objContent: str, scanId: str) -> str:
  tmpDir = tempfile.mkdtemp()
  filename = f"lungmesh{scanId}.obj"
  localPath = os.path.join(tmpDir, filename)
  with open(localPath, "w", encoding="utf-8") as f:
    f.write(objContent)
  storagePath = f"viewer3d/{scanId}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath