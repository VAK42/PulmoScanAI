from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from models.userModel import User
from models.scanModel import Scan
from api.deps import requireAdmin
from core.database import getDb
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
@router.get("/users")
async def getUsers(page: int = 1, limit: int = 20, search: str = "", admin: User = Depends(requireAdmin), db: AsyncSession = Depends(getDb)):
  offset = (page - 1) * limit
  query = select(User)
  if search:
    query = query.where(User.email.ilike(f"%{search}%") | User.fullName.ilike(f"%{search}%"))
  query = query.order_by(User.createdAt.desc()).offset(offset).limit(limit)
  result = await db.execute(query)
  users = result.scalars().all()
  return [{"id": u.id, "email": u.email, "fullName": u.fullName, "role": u.role, "createdAt": str(u.createdAt)} for u in users]