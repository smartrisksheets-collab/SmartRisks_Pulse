-- 082 down: forget bounced addresses and email ids. Owner emails go to those
-- addresses again. Safe to rerun.
BEGIN;

DROP TABLE IF EXISTS owner_email_bounces;
DROP INDEX IF EXISTS ix_owner_requests_email_id;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS email_id;

COMMIT;
