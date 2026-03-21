from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
class Nodule(Base):
  __tablename__ = "nodules"
  id = Column(Integer, primary_key=True, autoincrement=True)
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
  gradCamAxialPath = Column(String(500), nullable=True)
  gradCamCoronalPath = Column(String(500), nullable=True)
  gradCamSagittalPath = Column(String(500), nullable=True)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  scan = relationship("Scan", back_populates="nodules")