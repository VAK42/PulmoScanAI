-- Bucket Policies
DROP POLICY IF EXISTS "ctScans" ON storage.objects;
CREATE POLICY "ctScans" ON storage.objects 
AS PERMISSIVE 
FOR ALL 
TO service_role, anon, authenticated 
USING (bucket_id = 'ctScans') 
WITH CHECK (bucket_id = 'ctScans');

DROP POLICY IF EXISTS "reports" ON storage.objects;
CREATE POLICY "reports" ON storage.objects 
AS PERMISSIVE 
FOR ALL 
TO service_role, anon, authenticated 
USING (bucket_id = 'reports') 
WITH CHECK (bucket_id = 'reports');

-- Truncate All Tables
DO $$
DECLARE r RECORD;
BEGIN
FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public')
LOOP
EXECUTE 'TRUNCATE TABLE public.' || quote_ident(r.tablename) || ' RESTART IDENTITY CASCADE;';
END LOOP;
END $$;
