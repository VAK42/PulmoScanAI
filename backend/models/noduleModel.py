import uuid
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base

class Nodule(Base):
  __tablename__ = "nodules"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  scanId = Column(UUID(as_uuid=True), ForeignKey("scans.id"), nullable=False)
  bboxX1 = Column(Float)
  bboxY1 = Column(Float)
  bboxZ1 = Column(Float)
  bboxX2 = Column(Float)
  bboxY2 = Column(Float)
  bboxZ2 = Column(Float)
  centerXMm = Column(Float)
  centerYMm = Column(Float)
  centerZMm = Column(Float)
  diameterMm = Column(Float)
  detectionScore = Column(Float)
  riskScore = Column(Float)
  riskLabel = Column(String(20))
  growthRateMmPerMonth = Column(Float, nullable=True)
  gradCamAxialPath = Column(String(500), nullable=True)
  gradCamCoronalPath = Column(String(500), nullable=True)
  gradCamSagittalPath = Column(String(500), nullable=True)
  efficientnetLabel = Column(String(20), nullable=True)
  efficientnetCancer = Column(Float, nullable=True)
  efficientnetBenign = Column(Float, nullable=True)
  efficientnetInfection = Column(Float, nullable=True)
  efficientnetNormal = Column(Float, nullable=True)
  rawPatchPath = Column(String(500), nullable=True)
  gradCamVolumePath = Column(String(500), nullable=True)
  yoloDetectionPath = Column(String(500), nullable=True)
  isotropicSpacing = Column(Float, default=1.0)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  scan = relationship("Scan", back_populates="nodules")
