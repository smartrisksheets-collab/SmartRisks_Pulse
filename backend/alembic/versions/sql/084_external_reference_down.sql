-- 084 down: remove the public form reference and its counter. Safe to rerun.
BEGIN;

DELETE FROM id_counters WHERE scope = 'external';
DROP INDEX IF EXISTS uq_external_submissions_tenant_reference;
ALTER TABLE external_submissions DROP COLUMN IF EXISTS reference;

COMMIT;
