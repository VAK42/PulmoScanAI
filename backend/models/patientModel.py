import uuid
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
class Patient(Base):
  __tablename__ = "patients"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  userId = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
  mrn = Column(String(50), nullable=False)
  nationalId = Column(String(50), nullable=False)
  fullName = Column(String(255), nullable=False)
  dateOfBirth = Column(Date, nullable=False)
  gender = Column(String(20), nullable=False)
  smokingHistory = Column(Boolean, default=False, nullable=False)
  smokingYears = Column(Integer, default=0, nullable=False)
  familyHistory = Column(Boolean, default=False, nullable=False)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  updatedAt = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
  user = relationship("User")
  scans = relationship("Scan", back_populates="patient", cascade="all, delete-orphan")