import httpx
from supabase import create_client
from core.config import settings
supabaseClient = create_client(settings.supabase_url, settings.supabase_service_key) if settings.supabase_url else None
async def uploadFile(localPath: str, destinationPath: str) -> str:
  if not supabaseClient:
    return destinationPath
  with open(localPath, "rb") as f:
    supabaseClient.storage.from_("ctScans").upload(destinationPath, f, {"content-type": "application/octet-stream", "upsert": "true"})
  return destinationPath
async def getSignedUrl(storagePath: str, expiresIn: int = 3600) -> str:
  if not supabaseClient:
    return storagePath
  result = supabaseClient.storage.from_("ctScans").create_signed_url(storagePath, expiresIn)
  return result.get("signedURL", storagePath)
async def deleteFile(storagePath: str) -> None:
  if not supabaseClient:
    return
  supabaseClient.storage.from_("ctScans").remove([storagePath])
async def uploadReport(localPath: str, destinationPath: str) -> str:
  if not supabaseClient:
    return destinationPath
  with open(localPath, "rb") as f:
    supabaseClient.storage.from_("reports").upload(destinationPath, f, {"content-type": "application/pdf", "upsert": "true"})
  return destinationPath
async def getReportSignedUrl(storagePath: str, expiresIn: int = 3600) -> str:
  if not supabaseClient:
    return storagePath
  result = supabaseClient.storage.from_("reports").create_signed_url(storagePath, expiresIn)
  return result.get("signedURL", storagePath)