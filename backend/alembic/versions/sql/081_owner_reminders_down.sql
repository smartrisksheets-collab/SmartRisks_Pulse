-- 081 down: remove the reminder columns. A reminder's second link stops working. Safe to rerun.
BEGIN;

DROP INDEX IF EXISTS ix_owner_requests_urgent_queued;
DROP INDEX IF EXISTS ix_owner_requests_open;
DROP INDEX IF EXISTS uq_owner_requests_prev_token;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS prev_token_hash;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS urgent;

COMMIT;
