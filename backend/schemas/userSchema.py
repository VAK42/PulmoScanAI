from pydantic import BaseModel
from datetime import datetime
class UserProfile(BaseModel):
  id: int
  email: str
  fullName: str
  createdAt: datetime
class UpdateProfileRequest(BaseModel):
  fullName: str
class ChangePasswordRequest(BaseModel):
  oldPassword: str
  newPassword: str
class UsageResponse(BaseModel):
  scansUsedToday: int
  scansUsedThisMonth: int
  dailyLimit: int
  monthlyLimit: int