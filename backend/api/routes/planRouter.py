from sqlalchemy.ext.asyncio import AsyncSession
from schemas.planSchema import PlanResponse
from fastapi import APIRouter, Depends
from models.planModel import Plan
from core.database import getDb
from sqlalchemy import select
from typing import List
router = APIRouter(prefix="/plans", tags=["Plans"])
@router.get("", response_model=List[PlanResponse])
async def getPublicPlans(db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Plan).where(Plan.isActive == True).order_by(Plan.sortOrder))
  plans = result.scalars().all()
  return plans