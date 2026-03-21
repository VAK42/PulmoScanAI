import bcrypt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from jose import jwt, JWTError
from core.config import settings
def createAccessToken(data: dict, expiresDelta: timedelta | None = None) -> str:
  toEncode = data.copy()
  if expiresDelta:
    expire = datetime.now(timezone.utc) + expiresDelta
  else:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
  toEncode.update({"exp": expire, "type": "access"})
  encoded = jwt.encode(toEncode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
  return encoded
def createRefreshToken(data: dict) -> str:
  toEncode = data.copy()
  expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
  toEncode.update({"exp": expire, "type": "refresh"})
  encoded = jwt.encode(toEncode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
  return encoded
def verifyToken(token: str) -> dict:
  try:
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    return payload
  except JWTError:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Or Expired Token!")
def hashPassword(password: str) -> str:
  salt = bcrypt.gensalt()
  hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
  return hashed.decode("utf-8")
def verifyPassword(plainPassword: str, hashedPassword: str) -> bool:
  return bcrypt.checkpw(plainPassword.encode("utf-8"), hashedPassword.encode("utf-8"))