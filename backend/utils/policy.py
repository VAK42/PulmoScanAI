import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from core.config import settings
from sqlalchemy import text
async def applyProductionRlsPolicies():
  engine = create_async_engine(settings.database_url)
  async with engine.begin() as conn:
    print("Fetching All Tables In Public Schema...")
    result = await conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';"))
    tables = [row[0] for row in result.fetchall()]
    for table in tables:
      print(f"Securing Table: {table}")
      await conn.execute(text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY;'))
      await conn.execute(text(f'DROP POLICY IF EXISTS "{table}" ON "{table}";'))
      await conn.execute(text(f'CREATE POLICY "{table}" ON "{table}" AS PERMISSIVE FOR ALL TO service_role USING (true) WITH CHECK (true);'))
    print("Applying Storage Bucket Policies...")
    buckets = ["ctScans", "reports"]
    for bucket in buckets:
      print(f"Securing Storage Bucket: {bucket}")
      await conn.execute(text(f'DROP POLICY IF EXISTS "{bucket}" ON storage.objects;'))
      await conn.execute(text(f'CREATE POLICY "{bucket}" ON storage.objects AS PERMISSIVE FOR ALL TO service_role, anon, authenticated USING (bucket_id = \'{bucket}\') WITH CHECK (bucket_id = \'{bucket}\');'))
    print("All Production Policies Applied Successfully!")
  await engine.dispose()
if __name__ == "__main__":
  asyncio.run(applyProductionRlsPolicies())