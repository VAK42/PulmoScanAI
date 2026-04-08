import uuid
from sqlalchemy import Column, Integer, Float, String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
class Report(Base):
  __tablename__ = "reports"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  scanId = Column(UUID(as_uuid=True), ForeignKey("scans.id"), unique=True, nullable=False)
  overallRiskScore = Column(Float)
  noduleCount = Column(Integer)
  highestRiskLabel = Column(String(20))
  findingsJson = Column(JSONB)
  doctorAdvice = Column(Text)
  lungRadsCategory = Column(String(10), nullable=True)
  pdfPathWatermarked = Column(String(500), nullable=True)
  pdfPathClean = Column(String(500), nullable=True)
  objMeshPath = Column(String(500), nullable=True)
  nodulesJson3d = Column(JSONB, nullable=True)
  createdAt = Column(DateTime(timezone=True), server_default=func.now())
  scan = relationship("Scan", back_populates="report")