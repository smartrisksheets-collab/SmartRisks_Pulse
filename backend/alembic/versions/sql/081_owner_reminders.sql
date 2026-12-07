-- 081: owner reminders and the daily summary.
-- urgent: High and Critical incidents, emailed at once and reminded after 1 working
-- day instead of 3. prev_token_hash: the first link keeps working after the
-- reminder sends a fresh one. Expand only. Safe to rerun.
BEGIN;

ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS urgent          BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS prev_token_hash TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS uq_owner_requests_prev_token ON owner_requests (prev_token_hash);
CREATE INDEX IF NOT EXISTS ix_owner_requests_open ON owner_requests (tenant_id) WHERE status = 'open';
CREATE INDEX IF NOT EXISTS ix_owner_requests_urgent_queued ON owner_requests (created_at) WHERE status = 'queued' AND urgent;

-- Requests raised before this change: high severity incident requests are the urgent ones.
UPDATE owner_requests SET urgent = true
 WHERE record_type = 'incident' AND trigger = 'incident_high_severity' AND urgent = false;

COMMIT;
