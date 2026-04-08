from pydantic import BaseModel
from typing import Optional
class PlanResponse(BaseModel):
  planId: str
  nameEn: str
  nameVi: str
  priceVnd: int
  dailyScanLimit: int
  features: list[str] = []
  sortOrder: int = 0
  isDefault: bool = False
  isActive: bool
  class Config:
    from_attributes = True
class PlanUpdateRequest(BaseModel):
  nameEn: Optional[str] = None
  nameVi: Optional[str] = None
  priceVnd: Optional[int] = None
  dailyScanLimit: Optional[int] = None
  features: Optional[list[str]] = None
  sortOrder: Optional[int] = None
  isDefault: Optional[bool] = None
  isActive: Optional[bool] = None