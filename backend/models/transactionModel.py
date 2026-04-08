import uuid
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from core.database import Base
class Transaction(Base):
  __tablename__ = "transactions"
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  orderCode = Column(BigInteger, unique=True, index=True, nullable=False)
  userId = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  plan = Column(String(20), nullable=False)
  status = Column(String(20), default="pending")
  createdAt = Column(DateTime(timezone=True), server_default=func.now())