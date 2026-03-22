from pydantic import BaseModel
from datetime import datetime
from typing import Optional
class UploadResponse(BaseModel):
  scanId: str
  status: str
  estimatedWaitSeconds: int
class ScanStatusResponse(BaseModel):
  scanId: str
  status: str
  errorMessage: Optional[str] = None
class NoduleResult(BaseModel):
  id: int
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
class ScanResult(BaseModel):
  scanId: str
  status: str
  noduleCount: int
  lungRadsCategory: Optional[str] = None
  highestRiskLabel: Optional[str] = None
  overallRiskScore: Optional[float] = None
  findings: Optional[list] = None
  doctorAdvice: Optional[str] = None
  nodules: list[NoduleResult] = []
class ScanSummary(BaseModel):
  scanId: str
  originalFilename: str
  createdAt: datetime
  status: str
  noduleCount: Optional[int] = None
  highestRiskLabel: Optional[str] = None