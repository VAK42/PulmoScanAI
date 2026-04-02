import uuid
from sqlalchemy import Column, Integer, String, DateTime, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
class User(Base):
  __tablename__ = "users"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  email = Column(String(255), unique=True, nullable=False)
  passwordHash = Column(String(255), nullable=False)
  fullName = Column(String(100), nullable=False)
  role = Column(String(20), default="user")
  subscriptionPlan = Column(String(20), nullable=True)
  subscriptionExpiresAt = Column(DateTime(timezone=True), nullable=True)
  scansUsedToday = Column(Integer, default=0)
  scansUsedThisMonth = Column(Integer, default=0)
  lastScanResetDate = Column(Date, nullable=True)
  apiKey = Column(String(64), unique=True, nullable=True)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  updatedAt = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
  scans = relationship("Scan", back_populates="user", cascade="all, delete-orphan")
  patients = relationship("Patient", back_populates="user", cascade="all, delete-orphan")
  plan = relationship("Plan", primaryjoin="User.subscriptionPlan == Plan.planId", foreign_keys="[Plan.planId]", uselist=False, viewonly=True, overlaps="plan")