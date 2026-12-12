-- 085 down: drop the high_risk_basis column. Safe to rerun.
BEGIN;

ALTER TABLE snapshots_monthly DROP COLUMN IF EXISTS high_risk_basis;

COMMIT;
