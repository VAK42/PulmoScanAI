from sqlalchemy import Column, Integer, String, DateTime, BigInteger, ForeignKey
from sqlalchemy.sql import func
from core.database import Base
class Transaction(Base):
  __tablename__ = "transactions"
  orderCode = Column(BigInteger, primary_key=True, index=True)
  userId = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  plan = Column(String(20), nullable=False)
  status = Column(String(20), default="pending")
  createdAt = Column(DateTime(timezone=True), server_default=func.now())