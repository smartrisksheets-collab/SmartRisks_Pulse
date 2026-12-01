-- 080 down: remove owner response columns. Recorded answers are lost. Safe to rerun.
BEGIN;

ALTER TABLE incidents DROP COLUMN IF EXISTS owner_target_date;
DROP INDEX IF EXISTS ix_owner_requests_review;
ALTER TABLE owner_requests DROP CONSTRAINT IF EXISTS ck_owner_requests_review_status;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS review_note;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS reviewed_at;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS reviewed_by;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS review_status;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS responder_email;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS responder_name;
ALTER TABLE owner_requests DROP COLUMN IF EXISTS answer;

COMMIT;
