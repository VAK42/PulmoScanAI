from schemas.userSchema import UserProfile, UpdateProfileRequest, ChangePasswordRequest, UsageResponse
from fastapi import APIRouter, Depends, HTTPException, status
from core.security import hashPassword, verifyPassword
from sqlalchemy.ext.asyncio import AsyncSession
from api.deps import getCurrentUser
from models.userModel import User
from core.database import getDb
router = APIRouter(prefix="/user", tags=["User"])
@router.get("/profile", response_model=UserProfile)
async def getProfile(user: User = Depends(getCurrentUser)):
  return UserProfile(
    id=user.id,
    email=user.email,
    fullName=user.fullName,
    createdAt=user.createdAt
  )
@router.put("/profile", response_model=UserProfile)
async def updateProfile(request: UpdateProfileRequest, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  user.fullName = request.fullName
  await db.commit()
  await db.refresh(user)
  return UserProfile(
    id=user.id,
    email=user.email,
    fullName=user.fullName,
    createdAt=user.createdAt
  )
@router.post("/changePassword")
async def changePassword(request: ChangePasswordRequest, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  if not verifyPassword(request.oldPassword, user.passwordHash):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect Current Password!")
  user.passwordHash = hashPassword(request.newPassword)
  await db.commit()
  return {"detail": "Password Changed Successfully!"}
@router.get("/usage", response_model=UsageResponse)
async def getUsage(user: User = Depends(getCurrentUser)):
  planLimits = {
      "basic": 2,
      "pro": 50,
      "ultra": 200,
      "enterprise": 999999
  }
  dailyLimit = planLimits.get(getattr(user, "subscriptionPlan", "basic"), 2)
  return UsageResponse(
    scansUsedToday=user.scansUsedToday,
    scansUsedThisMonth=user.scansUsedThisMonth,
    dailyLimit=dailyLimit,
    monthlyLimit=999999
  )