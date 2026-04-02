from datetime import datetime, date
from pydantic import BaseModel
from typing import Optional
from uuid import UUID
class PatientBase(BaseModel):
  mrn: str
  nationalId: str
  fullName: str
  dateOfBirth: date
  gender: str
  smokingHistory: bool
  smokingYears: int
  familyHistory: bool
class PatientCreate(PatientBase):
  pass
class PatientUpdate(BaseModel):
  mrn: Optional[str] = None
  nationalId: Optional[str] = None
  fullName: Optional[str] = None
  dateOfBirth: Optional[date] = None
  gender: Optional[str] = None
  smokingHistory: Optional[bool] = None
  smokingYears: Optional[int] = None
  familyHistory: Optional[bool] = None
class PatientResponse(PatientBase):
  id: UUID
  userId: UUID
  createdAt: datetime
  updatedAt: datetime
  lastScanDate: Optional[datetime] = None
  highestRiskLabel: Optional[str] = None
  class Config:
    from_attributes = True