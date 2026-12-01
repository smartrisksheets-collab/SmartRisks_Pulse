-- 083: owner answer bell.
-- owner_answers_seen_at: when this user last opened the bell. Owner answers after it
-- count as unread. NULL means never opened (the bell then counts the last 14 days).
-- The index serves the bell's newest-answers list per workspace. Expand only. Safe to rerun.
BEGIN;

ALTER TABLE notification_prefs ADD COLUMN IF NOT EXISTS owner_answers_seen_at TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS ix_owner_requests_responded
    ON owner_requests (tenant_id, responded_at DESC) WHERE answer IS NOT NULL;

COMMIT;
