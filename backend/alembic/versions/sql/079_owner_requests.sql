-- 079: owner response loop. owner_requests holds one row per record, trigger
-- and event (for example one row per target date for "action due"), so a
-- trigger never emails twice for the same event. Rows start as 'queued' and a
-- scheduler job sends them, so no email leaves for a save that rolled back.
-- Only a SHA-256 hash of the response link token is stored.
-- owner_loop_settings holds the per-workspace trigger switches.
-- RLS on and anon/authenticated revoked, as for every new table. Safe to rerun.
BEGIN;

CREATE TABLE IF NOT EXISTS owner_requests (
    id             UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id      UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    record_type    TEXT        NOT NULL CHECK (record_type IN ('risk', 'incident')),
    record_id      TEXT        NOT NULL,
    trigger        TEXT        NOT NULL,
    event_key      TEXT        NOT NULL DEFAULT '',
    owner_name     TEXT,
    owner_email    TEXT,
    status         TEXT        NOT NULL DEFAULT 'queued' CHECK (status IN (
                       'queued', 'open', 'responded', 'awaiting', 'unreachable',
                       'no_owner', 'skipped_self', 'blocked_plan', 'cancelled')),
    token_hash     TEXT        UNIQUE,
    expires_at     TIMESTAMPTZ,
    send_attempts  INTEGER     NOT NULL DEFAULT 0,
    sent_at        TIMESTAMPTZ,
    reminded_at    TIMESTAMPTZ,
    awaiting_at    TIMESTAMPTZ,
    responded_at   TIMESTAMPTZ,
    responded_by   TEXT,
    response       JSONB,
    created_by     TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_owner_requests_event UNIQUE (tenant_id, record_type, record_id, trigger, event_key)
);

CREATE INDEX IF NOT EXISTS ix_owner_requests_tenant_status ON owner_requests (tenant_id, status);
CREATE INDEX IF NOT EXISTS ix_owner_requests_record ON owner_requests (tenant_id, record_type, record_id, trigger, created_at);
CREATE INDEX IF NOT EXISTS ix_owner_requests_queued ON owner_requests (created_at) WHERE status = 'queued';

CREATE TABLE IF NOT EXISTS owner_loop_settings (
    tenant_id   UUID        PRIMARY KEY REFERENCES tenants(id) ON DELETE CASCADE,
    triggers    JSONB       NOT NULL DEFAULT '{}'::jsonb,
    updated_by  TEXT,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE owner_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE owner_loop_settings ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON owner_requests FROM anon';
    EXECUTE 'REVOKE ALL ON owner_loop_settings FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON owner_requests FROM authenticated';
    EXECUTE 'REVOKE ALL ON owner_loop_settings FROM authenticated';
  END IF;
END $$;

COMMIT;
