from schemas.userSchema import AdminUserCreateRequest, AdminUserUpdateRequest, UserProfile
from schemas.planSchema import PlanResponse, PlanUpdateRequest
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from core.security import hashPassword
from sqlalchemy import select, func
from services import storageService
from models.userModel import User
from models.scanModel import Scan
from models.planModel import Plan
from api.deps import requireAdmin
from core.database import getDb
from typing import List
from uuid import UUID
router = APIRouter(prefix="/admin", tags=["Admin"])
@router.get("/stats")
async def getStats(admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  totalUsersResult = await db.execute(select(func.count(User.id)))
  totalUsers = totalUsersResult.scalar() or 0
  totalScansResult = await db.execute(select(func.count(Scan.id)))
  totalScans = totalScansResult.scalar() or 0
  return {
    "totalUsers": totalUsers,
    "totalScans": totalScans
  }
@router.get("/users", response_model=List[UserProfile])
async def getUsers(page: int = 1, limit: int = 20, search: str = "", admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  offset = (page - 1) * limit
  query = select(User)
  if search:
    query = query.where(User.email.ilike(f"%{search}%") | User.fullName.ilike(f"%{search}%"))
  query = query.order_by(User.createdAt.desc()).offset(offset).limit(limit)
  result = await db.execute(query)
  users = result.scalars().all()
  return users
@router.post("/users", response_model=UserProfile)
async def createUser(req: AdminUserCreateRequest, admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  existing = await db.execute(select(User).where(User.email == req.email))
  if existing.scalar_one_or_none():
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email Already Registered!")
  targetPlanResult = req.subscriptionPlan
  if not targetPlanResult:
    defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
    defaultPlan = defaultPlanResult.scalars().first()
    if not defaultPlan:
      raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No Default Subscription Plan Configured!")
    targetPlanResult = defaultPlan.planId
  user = User(
    email=req.email,
    fullName=req.fullName,
    passwordHash=hashPassword(req.password),
    role=req.role,
    subscriptionPlan=targetPlanResult,
    createdAt=req.createdAt
  )
  if req.id:
    user.id = req.id
  db.add(user)
  await db.commit()
  await db.refresh(user)
  return user
@router.put("/users/{userId}", response_model=UserProfile)
async def updateUser(userId: UUID, req: AdminUserUpdateRequest, admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  userResult = await db.execute(select(User).where(User.id == userId))
  user = userResult.scalar_one_or_none()
  if not user:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User Not Found!")
  if req.email:
    user.email = req.email
  if req.fullName:
    user.fullName = req.fullName
  if req.password:
    user.passwordHash = hashPassword(req.password)
  if req.role:
    user.role = req.role
  if req.subscriptionPlan:
    user.subscriptionPlan = req.subscriptionPlan
  user.createdAt = req.createdAt
  await db.commit()
  await db.refresh(user)
  return user
@router.get("/plans", response_model=List[PlanResponse])
async def getPlans(admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Plan).order_by(Plan.sortOrder))
  plans = result.scalars().all()
  return plans
@router.put("/plans/{planId}", response_model=PlanResponse)
async def updatePlan(planId: str, req: PlanUpdateRequest, admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Plan).where(Plan.planId == planId))
  plan = result.scalar_one_or_none()
  if not plan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan Not Found!")
  if req.nameEn is not None:
    plan.nameEn = req.nameEn
  if req.nameVi is not None:
    plan.nameVi = req.nameVi
  if req.priceVnd is not None:
    plan.priceVnd = req.priceVnd
  if req.dailyScanLimit is not None:
    plan.dailyScanLimit = req.dailyScanLimit
  if req.isActive is not None:
    plan.isActive = req.isActive
  if req.sortOrder is not None:
    plan.sortOrder = req.sortOrder
  if req.isDefault is not None:
    plan.isDefault = req.isDefault
  if req.features is not None:
    plan.features = req.features
  await db.commit()
  await db.refresh(plan)
  return plan
@router.delete("/users/{userId}")
async def deleteUser(userId: UUID, admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  userResult = await db.execute(select(User).where(User.id == userId))
  user = userResult.scalar_one_or_none()
  if not user:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User Not Found!")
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
  return {"detail": "User Deleted Successfully!"}