from sqlalchemy import Column, Integer, String, DateTime, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
class User(Base):
  __tablename__ = "users"
  id = Column(Integer, primary_key=True, autoincrement=True)
  email = Column(String(255), unique=True, nullable=False)
  passwordHash = Column(String(255), nullable=False)
  fullName = Column(String(100), nullable=False)
  role = Column(String(20), default="user")
  subscriptionPlan = Column(String(20), default="basic")
  scansUsedToday = Column(Integer, default=0)
  scansUsedThisMonth = Column(Integer, default=0)
  lastScanResetDate = Column(Date, nullable=True)
  apiKey = Column(String(64), unique=True, nullable=True)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  updatedAt = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
  scans = relationship("Scan", back_populates="user", cascade="all, delete-orphan")