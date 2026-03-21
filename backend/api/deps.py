from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.database import getDb
from core.security import verifyToken
from models.userModel import User
bearerScheme = HTTPBearer()
async def getCurrentUser(credentials: HTTPAuthorizationCredentials = Depends(bearerScheme), db: AsyncSession = Depends(getDb)) -> User:
  payload = verifyToken(credentials.credentials)
  userId = payload.get("sub")
  if userId is None:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Token Payload!")
  result = await db.execute(select(User).where(User.id == int(userId)))
  user = result.scalar_one_or_none()
  if user is None:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User Not Found!")
  return user
async def requireAdmin(user: User = Depends(getCurrentUser)) -> User:
  if user.role != "admin":
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin Access Required!")
  return user