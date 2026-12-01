-- 078 down: remove owner emails from the lookups row. Safe to rerun.
BEGIN;

ALTER TABLE lookups DROP COLUMN IF EXISTS risk_owner_emails;

COMMIT;
