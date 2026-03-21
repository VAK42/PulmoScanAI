import asyncio
from supabase import create_client
from core.config import settings
async def clearAllBuckets():
  client = create_client(settings.supabase_url, settings.supabase_service_key)
  buckets = ["ctScans", "reports"]
  for bucket in buckets:
    print(f"Clearing Bucket: {bucket}")
    res = client.storage.from_(bucket).list()
    if not res:
      print(f"Bucket {bucket} Is Already Empty!")
      continue
    paths = [file["name"] for file in res]
    client.storage.from_(bucket).remove(paths)
    print(f"Deleted {len(paths)} File(s) From {bucket}!")
  print("All Buckets Cleared Successfully!")
if __name__ == "__main__":
  asyncio.run(clearAllBuckets())