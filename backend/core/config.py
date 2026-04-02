from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os
load_dotenv(override=True)
class Settings(BaseSettings):
  access_token_expire_minutes: int
  refresh_token_expire_days: int
  det_score_threshold: float
  cls_score_threshold: float
  supabase_service_key: str
  payos_checksum_key: str
  det_pre_nms_top_k: int
  det_patch_size_x: int
  det_patch_size_y: int
  det_patch_size_z: int
  payos_client_id: str
  det_model_path: str
  cls_model_path: str
  eft_model_path: str
  jwt_secret_key: str
  det_nms_thr: float
  jwt_algorithm: str
  payos_api_key: str
  smtp_password: str
  supabase_url: str
  frontend_url: str
  database_url: str
  admin_email: str
  patch_size: int
  smtp_user: str
  redis_url: str
  smtp_host: str
  smtp_port: int
  class Config:
    env_file = ".env"
    env_file_encoding = "utf-8"
    protected_namespaces = ()
settings = Settings()