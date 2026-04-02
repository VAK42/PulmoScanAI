import uuid
from sqlalchemy import Column, String, Integer, Boolean, JSON, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from core.database import Base
class Plan(Base):
  __tablename__ = "plans"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  planId = Column(String(20), unique=True, nullable=False)
  nameEn = Column(String(100), nullable=False)
  nameVi = Column(String(100), nullable=False)
  priceVnd = Column(Integer, nullable=False, default=0)
  dailyScanLimit = Column(Integer, nullable=False, default=2)
  features = Column(JSON, default=[])
  sortOrder = Column(Integer, default=0)
  isDefault = Column(Boolean, default=False)
  isActive = Column(Boolean, default=True)
  updatedAt = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())