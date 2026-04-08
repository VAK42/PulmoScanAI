import secrets
from schemas.authSchema import RequestOtpRequest, VerifyRegisterRequest, LoginRequest, TokenResponse, RefreshRequest, ResetPasswordRequest
from core.security import createAccessToken, createRefreshToken, hashPassword, verifyPassword, verifyToken
from fastapi import APIRouter, Depends, HTTPException, Request, status
from core.redisClient import setOtp, getOtp, deleteOtp
from sqlalchemy.ext.asyncio import AsyncSession
from services.emailService import sendOtpEmail
from slowapi.util import get_remote_address
from models.planModel import Plan
from models.userModel import User
from core.config import settings
from core.database import getDb
from sqlalchemy import select
from slowapi import Limiter
limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/auth", tags=["Auth"])
def generateCode() -> str:
  return str(secrets.randbelow(900000) + 100000)
@router.post("/requestRegisterCode")
@limiter.limit("5/minute")
async def requestRegisterCode(request: Request, data: RequestOtpRequest, db: AsyncSession = Depends(getDb)):
  existing = await db.execute(select(User).where(User.email == data.email))
  if existing.scalar_one_or_none():
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email Already Registered!")
  code = generateCode()
  await setOtp(f"register:{data.email}", code, ttl=900)
  await sendOtpEmail(data.email, code, "register")
  return {"detail": "Verification Code Sent!"}
@router.post("/register", response_model=TokenResponse)
@limiter.limit("10/minute")
async def register(request: Request, data: VerifyRegisterRequest, db: AsyncSession = Depends(getDb)):
  storedCode = await getOtp(f"register:{data.email}")
  if not storedCode or storedCode != data.code:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Or Expired Verification Code!")
  existing = await db.execute(select(User).where(User.email == data.email))
  if existing.scalar_one_or_none():
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email Already Registered!")
  defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
  defaultPlan = defaultPlanResult.scalars().first()
  if not defaultPlan:
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No Default Subscription Plan Configured!")
  user = User(
    email=data.email,
    passwordHash=hashPassword(data.password),
    fullName=data.fullName,
    role="admin" if data.email == settings.admin_email else "user",
    subscriptionPlan=defaultPlan.planId
  )
  db.add(user)
  await db.commit()
  await db.refresh(user)
  await deleteOtp(f"register:{data.email}")
  accessToken = createAccessToken({"sub": str(user.id)})
  refreshToken = createRefreshToken({"sub": str(user.id)})
  return TokenResponse(accessToken=accessToken, refreshToken=refreshToken)
@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest, db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(User).where(User.email == data.email))
  user = result.scalar_one_or_none()
  if not user or not verifyPassword(data.password, user.passwordHash):
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Email Or Password!")
  accessToken = createAccessToken({"sub": str(user.id)})
  refreshToken = createRefreshToken({"sub": str(user.id)})
  return TokenResponse(accessToken=accessToken, refreshToken=refreshToken)
@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: RefreshRequest):
  payload = verifyToken(request.refreshToken)
  if payload.get("type") != "refresh":
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Refresh Token!")
  userId = payload.get("sub")
  accessToken = createAccessToken({"sub": userId})
  refreshToken = createRefreshToken({"sub": userId})
  return TokenResponse(accessToken=accessToken, refreshToken=refreshToken)
@router.post("/requestResetCode")
@limiter.limit("5/minute")
async def requestResetCode(request: Request, data: RequestOtpRequest, db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(User).where(User.email == data.email))
  user = result.scalar_one_or_none()
  if not user:
    return {"detail": "If This Email Exists, A Reset Code Has Been Sent!"}
  code = generateCode()
  await setOtp(f"reset:{data.email}", code, ttl=900)
  await sendOtpEmail(data.email, code, "reset")
  return {"detail": "If This Email Exists, A Reset Code Has Been Sent!"}
@router.post("/resetPassword")
@limiter.limit("5/minute")
async def resetPassword(request: Request, data: ResetPasswordRequest, db: AsyncSession = Depends(getDb)):
  storedCode = await getOtp(f"reset:{data.email}")
  if not storedCode or storedCode != data.code:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Or Expired Reset Code!")
  result = await db.execute(select(User).where(User.email == data.email))
  user = result.scalar_one_or_none()
  if not user:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User Not Found!")
  user.passwordHash = hashPassword(data.newPassword)
  await db.commit()
  await deleteOtp(f"reset:{data.email}")
  return {"detail": "Password Reset Successfully!"}