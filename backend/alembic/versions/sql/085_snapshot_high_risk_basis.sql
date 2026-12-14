-- 085: record which rule counted a monthly snapshot's high_risk_count.
-- 'inherent' = stored inherent band (every row written before this change).
-- 'rated'    = risk_status.rated_band, residual band where controls apply (decision 2026-12-12).
-- Deltas compare only rows counted on the same rule. Safe to rerun.
BEGIN;

ALTER TABLE snapshots_monthly
    ADD COLUMN IF NOT EXISTS high_risk_basis VARCHAR(16) NOT NULL DEFAULT 'inherent';

COMMIT;
