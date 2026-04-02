from pydantic import BaseModel, EmailStr
class RequestOtpRequest(BaseModel):
  email: EmailStr
class VerifyRegisterRequest(BaseModel):
  email: EmailStr
  password: str
  fullName: str
  code: str
class LoginRequest(BaseModel):
  email: EmailStr
  password: str
class TokenResponse(BaseModel):
  accessToken: str
  refreshToken: str
  tokenType: str = "bearer"
class RefreshRequest(BaseModel):
  refreshToken: str
class ResetPasswordRequest(BaseModel):
  email: EmailStr
  code: str
  newPassword: str