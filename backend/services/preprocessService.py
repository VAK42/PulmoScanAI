import numpy as np
import os
import pydicom
def loadVolume(filePath: str) -> tuple:
  if os.path.isfile(filePath):
    sliceFiles = [filePath]
  else:
    sliceFiles = sorted([os.path.join(filePath, f) for f in os.listdir(filePath) if f.endswith(".dcm")])
  slices = []
  for sf in sliceFiles:
    ds = pydicom.dcmread(sf)
    slices.append(ds)
  slices.sort(key=lambda s: float(s.ImagePositionPatient[2]))
  volumeNumpy = np.stack([s.pixel_array.astype(np.float32) for s in slices], axis=0)
  ps = slices[0].PixelSpacing
  st = float(slices[0].SliceThickness)
  spacing = [float(ps[0]), float(ps[1]), st]
  return volumeNumpy, spacing
def preprocessVolume(volumeNumpy: np.ndarray, originalSpacing: list) -> np.ndarray:
  clipped = np.clip(volumeNumpy, -1000, 400)
  normalized = (clipped - (-1000)) / (400 - (-1000))
  if not np.allclose(originalSpacing, [1.0, 1.0, 1.0], atol=0.01):
    import SimpleITK as sitk
    image = sitk.GetImageFromArray(normalized)
    image.SetSpacing([float(s) for s in originalSpacing])
    newSize = [int(round(osz * ospc)) for osz, ospc in zip(image.GetSize(), originalSpacing)]
    resampler = sitk.ResampleImageFilter()
    resampler.SetOutputSpacing([1.0, 1.0, 1.0])
    resampler.SetSize(newSize)
    resampler.SetInterpolator(sitk.sitkLinear)
    resampler.SetOutputDirection(image.GetDirection())
    resampler.SetOutputOrigin(image.GetOrigin())
    resampled = resampler.Execute(image)
    normalized = sitk.GetArrayFromImage(resampled)
  return normalized.astype(np.float32)
def cropPatch(volumeNumpy: np.ndarray, bbox: list, patchSize: int = 64) -> np.ndarray:
  centerX = int((bbox[0] + bbox[3]) / 2)
  centerY = int((bbox[1] + bbox[4]) / 2)
  centerZ = int((bbox[2] + bbox[5]) / 2)
  half = patchSize // 2
  shape = volumeNumpy.shape
  x1 = max(0, centerX - half)
  x2 = min(shape[0], centerX + half)
  y1 = max(0, centerY - half)
  y2 = min(shape[1], centerY + half)
  z1 = max(0, centerZ - half)
  z2 = min(shape[2], centerZ + half)
  patch = volumeNumpy[x1:x2, y1:y2, z1:z2]
  padded = np.zeros((patchSize, patchSize, patchSize), dtype=np.float32)
  padded[:patch.shape[0], :patch.shape[1], :patch.shape[2]] = patch
  return padded