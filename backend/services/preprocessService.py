import SimpleITK as sitk
import numpy as np
import pydicom
import os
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
  spacing = np.array([float(ps[0]), float(ps[1]), st], dtype=np.float64)
  origin = np.array([float(x) for x in slices[0].ImagePositionPatient], dtype=np.float64)
  return volumeNumpy, spacing, origin
def preprocessVolume(volumeNumpy: np.ndarray, originalSpacing: np.ndarray) -> np.ndarray:
  clipped = np.clip(volumeNumpy, -1000, 400)
  normalized = (clipped - (-1000)) / (400 - (-1000))
  if not np.allclose(originalSpacing, [1.0, 1.0, 1.0], atol=0.01):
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
def worldToVoxel(coordWorld: np.ndarray, origin: np.ndarray, spacing: np.ndarray) -> np.ndarray:
  return np.round((coordWorld - origin) / spacing).astype(int)
def voxelToWorld(coordVoxel: np.ndarray, origin: np.ndarray, spacing: np.ndarray) -> np.ndarray:
  return coordVoxel * spacing + origin
def cropPatch(volumeNumpy: np.ndarray, bboxVoxel: list, patchSize: int = 64) -> np.ndarray:
  zSize, ySize, xSize = volumeNumpy.shape
  centerX = int((bboxVoxel[0] + bboxVoxel[3]) / 2)
  centerY = int((bboxVoxel[1] + bboxVoxel[4]) / 2)
  centerZ = int((bboxVoxel[2] + bboxVoxel[5]) / 2)
  half = patchSize // 2
  x1 = max(0, centerX - half)
  x2 = min(xSize, centerX + half)
  y1 = max(0, centerY - half)
  y2 = min(ySize, centerY + half)
  z1 = max(0, centerZ - half)
  z2 = min(zSize, centerZ + half)
  patch = volumeNumpy[z1:z2, y1:y2, x1:x2]
  padded = np.zeros((patchSize, patchSize, patchSize), dtype=np.float32)
  dz = patch.shape[0]
  dy = patch.shape[1]
  dx = patch.shape[2]
  padded[:dz, :dy, :dx] = patch
  return padded