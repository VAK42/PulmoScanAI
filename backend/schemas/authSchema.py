from pydantic import BaseModel, EmailStr
class RegisterRequest(BaseModel):
  email: EmailStr
  password: str
  fullName: str
class LoginRequest(BaseModel):
  email: EmailStr
  password: str
class TokenResponse(BaseModel):
  accessToken: str
  refreshToken: str
  tokenType: str = "bearer"
class RefreshRequest(BaseModel):
  refreshToken: str