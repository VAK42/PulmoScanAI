from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from uuid import UUID
class UserProfile(BaseModel):
  id: UUID
  email: str
  fullName: str
  role: str
  subscriptionPlan: str
  features: list[str] = []
  createdAt: datetime
  class Config:
    from_attributes = True
class UpdateProfileRequest(BaseModel):
  fullName: str
class AdminUserCreateRequest(BaseModel):
  id: Optional[UUID] = None
  email: str
  fullName: str
  password: str
  role: str
  subscriptionPlan: str
  features: list[str] = []
  createdAt: datetime
class AdminUserUpdateRequest(BaseModel):
  id: UUID
  email: str
  fullName: str
  password: str
  role: str
  subscriptionPlan: str
  features: list[str] = []
  createdAt: datetime
class ChangePasswordRequest(BaseModel):
  oldPassword: str
  newPassword: str
class UsageResponse(BaseModel):
  scansUsedToday: int
  scansUsedThisMonth: int
  dailyLimit: int
  monthlyLimit: int