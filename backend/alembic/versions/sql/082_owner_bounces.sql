-- 082: owner email bounces.
-- email_id: the Resend id of the email that carried the request, so a bounce report
-- finds its requests. owner_email_bounces: addresses Resend reported as bounced,
-- complained or suppressed, per workspace. No more owner emails go to them until the
-- address is entered again on the owner list. Expand only. Safe to rerun.
BEGIN;

ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS email_id TEXT;
CREATE INDEX IF NOT EXISTS ix_owner_requests_email_id ON owner_requests (email_id) WHERE email_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS owner_email_bounces (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id  UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    email      TEXT NOT NULL,
    reason     TEXT NOT NULL CHECK (reason IN ('bounced', 'complained', 'suppressed')),
    detail     TEXT,
    email_id   TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_owner_email_bounces UNIQUE (tenant_id, email)
);

-- Only the server reads or writes this table: RLS on, and the Supabase API roles shut out.
ALTER TABLE owner_email_bounces ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON owner_email_bounces FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON owner_email_bounces FROM authenticated';
  END IF;
END $$;

COMMIT;
