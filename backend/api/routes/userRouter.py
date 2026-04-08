from schemas.userSchema import UserProfile, UpdateProfileRequest, ChangePasswordRequest, UsageResponse
from fastapi import APIRouter, Depends, HTTPException, status
from core.security import hashPassword, verifyPassword
from sqlalchemy.ext.asyncio import AsyncSession
from services import storageService
from api.deps import getCurrentUser
from models.userModel import User
from models.scanModel import Scan
from models.planModel import Plan
from core.database import getDb
from sqlalchemy import select
router = APIRouter(prefix="/user", tags=["User"])
@router.get("/profile", response_model=UserProfile)
async def getProfile(user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  targetPlanId = user.subscriptionPlan
  if not targetPlanId:
    defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
    defaultPlan = defaultPlanResult.scalars().first()
    if not defaultPlan:
      raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No Default Subscription Plan Configured!")
    targetPlanId = defaultPlan.planId
  return UserProfile(
    id=user.id,
    email=user.email,
    fullName=user.fullName,
    role=user.role or "user",
    subscriptionPlan=targetPlanId,
    features=user.plan.features if user.plan else [],
    createdAt=user.createdAt
  )
@router.put("/profile", response_model=UserProfile)
async def updateProfile(request: UpdateProfileRequest, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  user.fullName = request.fullName
  await db.commit()
  await db.refresh(user)
  targetPlanId = user.subscriptionPlan
  if not targetPlanId:
    defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
    defaultPlan = defaultPlanResult.scalars().first()
    if not defaultPlan:
      raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No Default Subscription Plan Configured!")
    targetPlanId = defaultPlan.planId
  return UserProfile(
    id=user.id,
    email=user.email,
    fullName=user.fullName,
    role=user.role or "user",
    subscriptionPlan=targetPlanId,
    features=user.plan.features if user.plan else [],
    createdAt=user.createdAt
  )
@router.post("/changePassword")
async def changePassword(request: ChangePasswordRequest, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  if not verifyPassword(request.oldPassword, user.passwordHash):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect Current Password!")
  user.passwordHash = hashPassword(request.newPassword)
  await db.commit()
  return {"detail": "Password Changed Successfully!"}
@router.delete("/profile")
async def deleteProfile(user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).where(Scan.userId == user.id))
  scans = result.scalars().all()
  for scan in scans:
    if scan.storagePath:
      try:
        await storageService.deleteFile(scan.storagePath)
      except:
        pass
    await db.delete(scan)
  await db.delete(user)
  await db.commit()
  return {"detail": "Account Deleted Successfully!"}
@router.get("/usage", response_model=UsageResponse)
async def getUsage(user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  plan = user.plan
  if not plan:
    planId = user.subscriptionPlan
    if not planId:
      defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
      defaultPlan = defaultPlanResult.scalars().first()
      if not defaultPlan:
         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No Default Subscription Plan Configured!")
      plan = defaultPlan
    else:
      planResult = await db.execute(select(Plan).where(Plan.planId == planId))
      plan = planResult.scalar_one_or_none()
  dailyLimit = plan.dailyScanLimit if plan else 2
  return UsageResponse(
    scansUsedToday=user.scansUsedToday,
    scansUsedThisMonth=user.scansUsedThisMonth,
    dailyLimit=dailyLimit,
    monthlyLimit=999999
  )