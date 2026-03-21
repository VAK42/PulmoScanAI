import uuid
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
class Scan(Base):
  __tablename__ = "scans"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  userId = Column(Integer, ForeignKey("users.id"), nullable=False)
  originalFilename = Column(String(255))
  fileFormat = Column(String(20))
  storagePath = Column(String(500))
  status = Column(String(20), default="pending")
  errorMessage = Column(Text, nullable=True)
  patientAge = Column(Integer, nullable=True)
  patientGender = Column(String(10), nullable=True)
  smokingHistory = Column(Boolean, nullable=True)
  smokingYears = Column(Integer, nullable=True)
  familyHistory = Column(Boolean, nullable=True)
  processingStartedAt = Column(DateTime(timezone=True), nullable=True)
  processingFinishedAt = Column(DateTime(timezone=True), nullable=True)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  user = relationship("User", back_populates="scans")
  nodules = relationship("Nodule", back_populates="scan", cascade="all, delete-orphan")
  report = relationship("Report", back_populates="scan", uselist=False, cascade="all, delete-orphan")