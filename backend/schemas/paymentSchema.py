from pydantic import BaseModel
class CreatePaymentRequest(BaseModel):
  plan: str
class PaymentResponse(BaseModel):
  checkoutUrl: str