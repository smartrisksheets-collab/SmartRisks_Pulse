-- 086 down: drop the Pulse notice columns. Safe to rerun.
BEGIN;

ALTER TABLE accounts DROP COLUMN IF EXISTS notice_accepted_ua;
ALTER TABLE accounts DROP COLUMN IF EXISTS notice_accepted_at;
ALTER TABLE accounts DROP COLUMN IF EXISTS notice_version;

COMMIT;
