import time
from schemas.paymentSchema import CreatePaymentRequest, PaymentResponse
from fastapi import APIRouter, Depends, HTTPException, Request, status
from datetime import datetime, timedelta, timezone
from models.transactionModel import Transaction
from sqlalchemy.ext.asyncio import AsyncSession
from api.deps import getCurrentUser
from models.planModel import Plan
from models.userModel import User
from core.config import settings
from core.database import getDb
from sqlalchemy import select
from payos import PayOS
router = APIRouter(prefix="/payment", tags=["Payment"])
payosClient = PayOS(
  client_id=settings.payos_client_id,
  api_key=settings.payos_api_key,
  checksum_key=settings.payos_checksum_key
)
@router.post("/create", response_model=PaymentResponse)
async def createPayment(req: CreatePaymentRequest, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  targetPlanId = req.plan.lower()
  planResult = await db.execute(select(Plan).where(Plan.planId == targetPlanId))
  planRecord = planResult.scalar_one_or_none()
  userPlan = user.plan
  if userPlan and not userPlan.isDefault:
      raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Subscription Already Active! Please Wait For Expiration To Change Plans.")
  if not planRecord or not planRecord.isActive or planRecord.priceVnd <= 0:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Plan Selection!")
  orderCode = int(time.time())
  tx = Transaction(
    orderCode=orderCode,
    userId=user.id,
    plan=targetPlanId,
    status="pending"
  )
  db.add(tx)
  await db.commit()
  domain = settings.frontend_url
  try:
    from payos.types import CreatePaymentLinkRequest
    payment_request = CreatePaymentLinkRequest(
      order_code=orderCode,
      amount=planRecord.priceVnd,
      description=f"PulmoScan {planRecord.nameEn}",
      cancel_url=f"{domain}/",
      return_url=f"{domain}/dashboard",
      items=[{
        "name": f"PulmoScan {planRecord.nameEn} Plan",
        "quantity": 1,
        "price": planRecord.priceVnd
      }],
      buyer_name=user.fullName,
      buyer_email=user.email
    )
    result = payosClient.payment_requests.create(payment_data=payment_request)
    checkout_url = getattr(result, "checkout_url", "")
    if not checkout_url:
       raise ValueError("Checkout URL Is Empty!")
    return PaymentResponse(checkoutUrl=checkout_url)
  except Exception as e:
    print(f"PAYOS ERROR: {str(e)}")
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
@router.get("/sync/{orderCode}")
async def syncStatus(orderCode: int, db: AsyncSession = Depends(getDb)):
  try:
    info = payosClient.getPaymentLinkInformation(orderCode)
    if info.status == "PAID":
      result = await db.execute(select(Transaction).where(Transaction.orderCode == orderCode))
      tx = result.scalar_one_or_none()
      if not tx:
         result = await db.execute(select(Transaction).where(Transaction.status == "pending").order_by(Transaction.createdAt.desc()).limit(1))
         tx = result.scalar_one_or_none()
      if tx and tx.status == "pending":
          tx.status = "success"
          uResult = await db.execute(select(User).where(User.id == tx.userId))
          user = uResult.scalar_one_or_none()
          if user:
            user.subscriptionPlan = tx.plan
            user.subscriptionExpiresAt = datetime.now(timezone.utc) + timedelta(days=30)
          await db.commit()
          return {"status": "updated", "plan": tx.plan}
    return {"status": info.status}
  except Exception as e:
    return {"status": "error", "detail": str(e)}
@router.post("/webhook")
async def webhookHandler(request: Request, db: AsyncSession = Depends(getDb)):
  try:
    data = await request.json()
    try:
      webhookData = payosClient.verifyPaymentWebhookData(data)
    except AttributeError:
      webhookData = payosClient.webhooks.verify(data)
    code = getattr(webhookData, "code", "")
    if code == "00":
      orderCode = getattr(webhookData, "orderCode", None)
      if orderCode:
        result = await db.execute(select(Transaction).where(Transaction.orderCode == orderCode))
        tx = result.scalar_one_or_none()
        if tx and tx.status == "pending":
          tx.status = "success"
          userResult = await db.execute(select(User).where(User.id == tx.userId))
          user = userResult.scalar_one_or_none()
          if user:
            user.subscriptionPlan = tx.plan
            user.subscriptionExpiresAt = datetime.now(timezone.utc) + timedelta(days=30)
          await db.commit()
    return {"error": 0, "message": "Ok", "data": None}
  except Exception as e:
    return {"error": -1, "message": str(e), "data": None}