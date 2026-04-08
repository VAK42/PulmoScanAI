from typing import Any, Optional, List
from pydantic import BaseModel
from datetime import datetime
from uuid import UUID

class UploadResponse(BaseModel):
  scanId: UUID
  status: str
  estimatedWaitSeconds: int

class ScanStatusResponse(BaseModel):
  scanId: UUID
  status: str
  errorMessage: Optional[str] = None

class NoduleResult(BaseModel):
  id: UUID
  bboxX1: float
  bboxY1: float
  bboxZ1: float
  bboxX2: float
  bboxY2: float
  bboxZ2: float
  centerXMm: float
  centerYMm: float
  centerZMm: float
  diameterMm: float
  detectionScore: float
  riskScore: Optional[float] = None
  riskLabel: Optional[str] = None
  growthRateMmPerMonth: Optional[float] = None
  efficientnetLabel: Optional[str] = None
  efficientnetCancer: Optional[float] = None
  efficientnetBenign: Optional[float] = None
  efficientnetInfection: Optional[float] = None
  efficientnetNormal: Optional[float] = None
  gradCamUrlAxial: Optional[str] = None
  gradCamUrlCoronal: Optional[str] = None
  gradCamUrlSagittal: Optional[str] = None
  rawPatchUrl: Optional[str] = None
  gradCamVolumeUrl: Optional[str] = None
  isotropicSpacing: float = 1.0
  yoloDetectionUrl: Optional[str] = None  # ảnh crop nodule YOLO với bbox

class LongitudinalEntry(BaseModel):
  scanId: UUID
  createdAt: datetime
  noduleCount: int
  overallRiskScore: Optional[float] = None
  nodules: list[NoduleResult] = []

class ScanResult(BaseModel):
  scanId: UUID
  status: str
  createdAt: datetime
  patientName: Optional[str] = None
  noduleCount: int
  linkedScanId: Optional[UUID] = None
  lungRadsCategory: Optional[str] = None
  highestRiskLabel: Optional[str] = None
  overallRiskScore: Optional[float] = None
  findings: Optional[Any] = None
  doctorAdvice: Optional[str] = None
  patientMeta: Optional[dict] = None
  volumeDepth: Optional[int] = None
  volumeHeight: Optional[int] = None
  volumeWidth: Optional[int] = None
  objMeshUrl: Optional[str] = None
  nodulesJson3d: Optional[List[Any]] = None
  nodules: list[NoduleResult] = []

class ScanSummary(BaseModel):
  scanId: UUID
  originalFilename: str
  createdAt: datetime
  status: str
  noduleCount: Optional[int] = None
  highestRiskLabel: Optional[str] = None
  patientName: Optional[str] = None

class ScanHistoryResponse(BaseModel):
  scans: list[ScanSummary]
  total: int
