import time
from schemas.paymentSchema import CreatePaymentRequest, PaymentResponse
from fastapi import APIRouter, Depends, HTTPException, Request, status
from models.transactionModel import Transaction
from sqlalchemy.ext.asyncio import AsyncSession
from api.deps import getCurrentUser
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
  plan = req.plan.lower()
  prices = {"pro": 7595000, "ultra": 25375000}
  if plan not in prices:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Plan Selection!")
  orderCode = int(time.time() * 1000) % 9007199254740991
  tx = Transaction(
    orderCode=orderCode,
    userId=user.id,
    plan=plan,
    status="pending"
  )
  db.add(tx)
  await db.commit()
  domain = settings.frontend_url
  try:
    paymentData = {
      "orderCode": orderCode,
      "amount": prices[plan],
      "description": f"PulmoScan {plan.capitalize()}",
      "cancelUrl": f"{domain}/",
      "returnUrl": f"{domain}/dashboard"
    }
    try:
      from payos.types import CreatePaymentLinkRequest
      payment_request = CreatePaymentLinkRequest(**paymentData)
      result = payosClient.createPaymentLink(payment_request)
      checkoutUrl = getattr(result, "checkoutUrl", "")
    except AttributeError:
      result = payosClient.payment_requests.create(payment_data=paymentData)
      checkoutUrl = getattr(result, "checkoutUrl", "")
    if not checkoutUrl:
       raise ValueError("Checkout URL Is Empty!")
    return PaymentResponse(checkoutUrl=checkoutUrl)
  except Exception as e:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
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
          await db.commit()
    return {"error": 0, "message": "Ok", "data": None}
  except Exception as e:
    return {"error": -1, "message": str(e), "data": None}