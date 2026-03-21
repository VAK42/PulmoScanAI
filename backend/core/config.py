from pydantic_settings import BaseSettings
class Settings(BaseSettings):
  database_url: str = "postgresql+asyncpg://postgres.xrosanatxijewyrkxhzp:Vak%4014122005VAK42@aws-1-ap-south-1.pooler.supabase.com:5432/postgres"
  supabase_service_key: str = "sb_publishable_okA776s3vxlRUjSeqeSULA_PjiZlr0v"
  supabase_url: str = "https://xrosanatxijewyrkxhzp.supabase.co"
  smtp_user: str = "23017215@st.phenikaa-uni.edu.vn"
  smtp_password: str = "slaecnxglbgcrwjh"
  smtp_host: str = "smtp.gmail.com"
  smtp_port: int = 587
  jwt_secret_key: str = "37187752040800378435819813773681946644883019852417695434118276252078029397247"
  jwt_algorithm: str = "HS256"
  frontend_url: str = "http://localhost:3000"
  redis_url: str = "redis://redis:6379/0"
  access_token_expire_minutes: int = 30
  refresh_token_expire_days: int = 7
  det_model_path: str = "mlModels/retinanet.pth"
  cls_model_path: str = "mlModels/cls.pth"
  det_patch_size_x: int = 128
  det_patch_size_y: int = 128
  det_patch_size_z: int = 128
  det_nms_thr: float = 0.1
  patch_size: int = 64
  class Config:
    env_file = ".env"
    env_file_encoding = "utf-8"
    protected_namespaces = ()
settings = Settings()