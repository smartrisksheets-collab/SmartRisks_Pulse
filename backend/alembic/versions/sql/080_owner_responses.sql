-- 080: owner responses. An owner's answer is stored on its owner_requests row
-- with who answered (links can be forwarded) and, for answers the risk team
-- must check, a review state. Incidents get owner_target_date, the date the
-- owner commits to when acknowledging. Expand only. Safe to rerun.
BEGIN;

ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS answer          TEXT;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS responder_name  TEXT;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS responder_email TEXT;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS review_status   TEXT;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS reviewed_by     TEXT;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS reviewed_at     TIMESTAMPTZ;
ALTER TABLE owner_requests ADD COLUMN IF NOT EXISTS review_note     TEXT;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_owner_requests_review_status') THEN
    ALTER TABLE owner_requests ADD CONSTRAINT ck_owner_requests_review_status
      CHECK (review_status IS NULL OR review_status IN ('pending', 'approved', 'rejected'));
  END IF;
END $$;

CREATE INDEX IF NOT EXISTS ix_owner_requests_review ON owner_requests (tenant_id, review_status);

ALTER TABLE incidents ADD COLUMN IF NOT EXISTS owner_target_date DATE;

COMMIT;
