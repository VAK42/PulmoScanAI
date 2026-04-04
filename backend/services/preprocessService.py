import numpy as np
import pydicom
import os
def loadVolume(filePath: str) -> tuple:
  dcm_files = []
  for root, dirs, files in os.walk(filePath):
    for f in files:
      if f.lower().endswith(".dcm"):
        dcm_files.append(os.path.join(root, f))
  if dcm_files:
    sliceFiles = sorted(dcm_files)
    slices = [pydicom.dcmread(sf) for sf in sliceFiles]
    slices.sort(key=lambda s: float(s.ImagePositionPatient[2]) if hasattr(s, 'ImagePositionPatient') else 0)
    spacingX = float(slices[0].PixelSpacing[0]) if hasattr(slices[0], "PixelSpacing") else 1.0
    spacingY = float(slices[0].PixelSpacing[1]) if hasattr(slices[0], "PixelSpacing") else 1.0
    spacingZ = float(slices[0].SliceThickness) if hasattr(slices[0], "SliceThickness") else 1.0
    spacing = np.array([spacingX, spacingY, spacingZ], dtype=np.float64)
    origin = np.array(slices[0].ImagePositionPatient, dtype=np.float64) if hasattr(slices[0], "ImagePositionPatient") else np.array([0, 0, 0], dtype=np.float64)
    volumeData = []
    for s in slices:
      slope = float(getattr(s, "RescaleSlope", 1))
      intercept = float(getattr(s, "RescaleIntercept", 0))
      hu_slice = s.pixel_array.astype(np.float32) * slope + intercept
      volumeData.append(hu_slice)
    volumeNumpy = np.stack(volumeData, axis=0)
    return volumeNumpy, spacing, origin
  raise ValueError("No Valid DICOM Files Found In Study Directory!")
def preprocessVolume(volumeNumpy: np.ndarray, originalSpacing: np.ndarray) -> np.ndarray:
  clipped = np.clip(volumeNumpy, -1000, 400)
  normalized = (clipped - (-1000)) / (400 - (-1000))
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
def extractAxialSlice(volumeNumpy: np.ndarray, bboxVoxel: list, imgSize: int = 224) -> np.ndarray:
  import cv2
  centerZ = int((bboxVoxel[2] + bboxVoxel[5]) / 2)
  centerZ = max(0, min(centerZ, volumeNumpy.shape[0] - 1))
  sliceData = volumeNumpy[centerZ, :, :]
  sliceU8 = (np.clip(sliceData, 0.0, 1.0) * 255).astype(np.uint8)
  sliceResized = cv2.resize(sliceU8, (imgSize, imgSize), interpolation=cv2.INTER_LINEAR)
  sliceRgb = np.stack([sliceResized, sliceResized, sliceResized], axis=-1)
  return sliceRgb