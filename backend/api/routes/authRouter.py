from core.security import createAccessToken, createRefreshToken, hashPassword, verifyPassword, verifyToken
from schemas.authSchema import RegisterRequest, LoginRequest, TokenResponse, RefreshRequest
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi.util import get_remote_address
from models.userModel import User
from core.database import getDb
from sqlalchemy import select
from slowapi import Limiter
limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/auth", tags=["Auth"])
@router.post("/register", response_model=TokenResponse)
@limiter.limit("10/minute")
async def register(request: Request, data: RegisterRequest, db: AsyncSession = Depends(getDb)):
  existing = await db.execute(select(User).where(User.email == data.email))
  if existing.scalar_one_or_none():
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email Already Registered!")
  user = User(
    email=data.email,
    passwordHash=hashPassword(data.password),
    fullName=data.fullName,
    role="admin" if data.email == settings.admin_email else "user"
  )
  db.add(user)
  await db.commit()
  await db.refresh(user)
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