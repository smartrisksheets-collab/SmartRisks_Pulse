# SmartRisk Pulse v2, Session Archive

Older session summaries moved out of `SMARTRISK_V2_BUILD.md`, which keeps only the last 3. Read this file only when a decision's history is needed.

---

### Session 38: December 12, 2026, Report Builder Uses the Residual Rating for Controlled Risks

Built on staging 07df63c from partner feedback (WhatsApp): the report summary said "7 risks are rated High or Critical" while those risks had controls and residuals of 3 to 6. Pushed to staging at the user's request. Migration 085.

**Completed:**
- `services/risk_status.py`: `has_controls_applied`, `rated_band` and `is_rated_elevated`. Control effectiveness above 0 with a residual on file: the residual's band on the workspace matrix. Otherwise the stored inherent band.
- `services/report.py`: `_fetch_risks` takes the matrix config and sets each report row's `level`, `level_index`, `is_elevated` from `rated_band`; `inherent_level`, `inherent_level_index`, `inherent_elevated` keep the original. Every block, the PDF and the PPTX follow (summary sentence, KPIs, distribution, top risks, decisions needed, ownership, findings, recommendations). Top risks uses `band_count` (was 5 bands when no matrix was set).
- `services/report_facts.py` and `services/ai_report.py`: AI facts add `inherent_elevated` (sent as `elevated_before_controls`); a new guard says levels and the elevated count are residual-rated where controls apply.
- Dashboard and snapshots (user's choice on a decision card): `services/snapshot.count_rated_elevated` is the one elevated count for `dashboard._get_kpis` and `compute_live_kpis`. Migration 085 (`085_snapshot_high_risk_basis.sql` and `_down.sql`) adds `snapshots_monthly.high_risk_basis` ('inherent' on old rows, 'rated' on new). The dashboard delta and the report High Risks arrow compare only rows counted on the same rule.
- `docs/SMARTRISK_V2_CHECKS.md`: check B17 and a lessons-learned row.
- Tests: `tests/test_report_rated_band.py` (10). Full suite 413 passed on a fresh database; migration upgrade, downgrade one, upgrade passed; ruff clean. Patch and notes: /mnt/project-files/fixes/report-residual-rating.patch and .md.

**Incomplete:**
- Run SQL 085 in Supabase (staging, then prod before merge) before the backend deploys. SQL 084 is still outstanding from Session 37.
- AI narrative with a real Anthropic key not tested in the sandbox: regenerate "Write AI text" on staging and read it.
- The High Risks arrow on the dashboard and report stays blank until two snapshots counted on the rated band exist (from the next monthly snapshot onward).
- Register page, Home and the brief still use the stored inherent `is_elevated` flag; not in scope of this fix.

### Session 37: December 8, 2026, Partner Email Redesign (18 Emails), EXT Reference, Workspace Logo on Owner Reply and PIN Pages

Built on staging 311fef8 from the partner's 18 email designs (/mnt/project-files/emails/redesign/). Pushed to staging at the user's request, together with the workspace logo fix. Migration 084.

**Completed:**
- New `backend/app/services/email_layout.py`: one card for every email (header, 4px teal bar, body parts, footer with the reason and the company line). Workspace emails (public form, submission link, invite, escalation, owner follow-ups, brief, report) lead with the workspace logo from Settings (first letter on teal when none) and name; SmartRisk appears only in the footer. Password reset and set, trial ended, payment receipt (workspace name as a badge) and internal emails (Ask Pulse gaps, feedback) stay SmartRisk-branded. Every part escapes its text; `safe_colour()` keeps report colours from the request out of style attributes.
- `services/email.py`, `services/submission.py` (submission link emails), `services/feedback.py` rebuilt on the layout. Callers pass the workspace logo (`external.py`, `submission.py`, `user.py`, `owner_loop.py`, `scheduler/jobs.py`, `routes/reports.py`, brief via `BriefMeta.logo_url`).
- Migration 084 (`084_external_reference.sql` and `_down.sql`): `external_submissions.reference` (EXT-YYYY-NNNN), backfilled per workspace in date order, unique per workspace, id counter scope `external` seeded. New public submissions take the next number (`external._next_reference`, workspace local year); it shows in emails 01 to 03 and in the submit response (`reference`).
- Returned public submission: the button is "Submit again" and opens the same public form (`/external/risk` or `/external/incident?workspace_id=`).
- Report email: tiles, posture and summary only from the report data (executive-dashboard KPIs, else only the block figures present); posture cells only when present. Brief: tiles from the payload (updates, top band count, new incidents), the elevated risk action kept as a note, and the button now uses the app address (`FRONTEND_URL`) instead of the fixed `app.smartrisksheets.com`.
- Escalation email now has the incident title, owner and an "Open the incident" link (`/incidents?incident=<id>`).
- Workspace logo fix: owner reply page (`OwnerRespond.tsx`, `RespondView.logo_url`) and Workspace PIN page (`VerifyPin.tsx`, `WorkspaceResponse.logo_url`) show the workspace logo instead of a fixed SR badge.
- Tests: `tests/test_email_redesign.py` (10), `tests/test_workspace_logo.py`, owner loop fakes accept `logo_url`. Full suite 403 passed on a fresh database; migration upgrade, downgrade one, upgrade passed; SQL 084 run twice on seeded rows (backfill EXT-2025-0001, EXT-2026-0002, counter 2). Frontend lint (1 existing warning in `RecycleBinModal.tsx`) and build passed.
- Previews of all 18 built emails (desktop and phone): /mnt/project-files/emails/redesign-built/.
- "Owner Follow-up" now reads "Follow-up" everywhere it shows: the Settings tab and its title and messages (`Settings.tsx`, `OwnerLoopSettings.tsx`), the owner reply page subtitle (`OwnerRespond.tsx`), the help entry (`help_registry.py`) and the audit and error text in `owner_loop.py`. Route `/owner-follow-up` and code names unchanged.
- Top bar bell dropdown: heading "Owner answers" now reads "Notifications", the link "See all notifications", with matching button and screen reader labels and empty text (`NotificationBell.tsx`).

**Incomplete:**
- Run SQL 084 in Supabase (staging, then prod before merge) before the backend deploys.
- Send real test emails from staging (invite, password reset, public form submit and return) and check them in Gmail and Outlook.

---

### Session 36: December 2, 2026, Partner Feedback Polish (Follow-ups, Review Window, AI Currency, AI Analysis on Reopen)

Built on staging a424212 from the partner's WhatsApp feedback. Pushed to staging at the user's request. No migration.

**Completed:**
- Sidebar, page title and help entry: "Owner Follow-up" renamed "Follow-ups" (route `/owner-follow-up` unchanged so emailed and bookmarked links keep working). The Settings tab keeps its name.
- Follow-ups review window: full modal width (920px) and at most 640px tall; details on the left, the review form on the right from 760px wide, one column on phones. New classes `.modal-review`, `.modal-review-grid` in `index.css`.
- AI currency: `services/settings.get_ai_config` now returns the workspace `currency` (`tenants.currency_symbol`, default ₦), and `services/settings.ai_system()` builds every AI system prompt (base rules, then the currency rule, then the workspace policy). Used by `ai_incident`, `ai_incident_page`, `ai_unified`, `ai_risk`, `ai_report` and `ai_executive` (which now also gets the workspace policy).
- Incident AI analysis on reopen: the analysis was already saved on the incident (`ai_impact`, `ai_actions`), but the panel kept a cached copy without it. `IncidentPanel.tsx` now refreshes the incident queries after generating.
- Tests: `tests/test_ai_currency.py` (5); full suite 385 passed before the new file.
- Security (found while listing emails): names, descriptions and notes typed by public submitters, submission link users and staff were put into email HTML unescaped, so a public submitter could send live links or markup from the workspace's sender to any address. Escaped in `services/email.py` (public form confirmation, approved, returned, invite, payment receipt, header and footer), `services/submission.py` (received, outcome) and `services/feedback.py`. Tests: `tests/test_email_escape.py` (6, all fail without the fix); full suite 391 passed.
- Email catalogue for the partner's redesign: /mnt/project-files/emails/SmartRisk-Email-Catalogue.pdf (18 emails, trigger, recipient, subject, template, preview) with each preview's HTML in previews/.

**Incomplete:**
- Partner's email redesign: waiting for the designs back.

---

### Session 35: December 1, 2026, Owner Response Loop Batches 1 to 5 (Owner Emails, Triggers, Responses, Reminders, Bounces)

Built on staging 30728cc from partner Eddu's brief (29 November 2026). The user is building Feature 2 (close the loop with risk and incident owners) in 5 batches; Feature 1 (AI insight approval) is on hold. Assessment: /mnt/project-files/analysis/owner-loop-assessment.md.

**Completed:**

**1. Owner emails (migration 078)**
- `lookups.risk_owner_emails` JSONB {owner name: email}, backfilled from each owner's latest valid risk email; emails already set are kept on rerun.
- `services/lookup.py`: emails validated (email-validator, no DNS), trimmed and lowercased; blank drops an email; unknown owners rejected; emails of removed owners drop off. `resolve_owner_email` and `owner_email_for` are the one place an owner's email is decided (record email first, then the list).
- Settings, Risk Configuration: Owner Emails card under Dept/Risk Owner.
- Tests: `tests/test_owner_emails.py` (7).

**2. Triggers, owner email, send queue, Settings switches (migration 079)**
- `owner_requests` and `owner_loop_settings` tables (RLS on). `services/owner_loop.py`: 6 triggers (risk escalated or over appetite, action due, incident assigned, high severity, resolution overdue, closure incomplete off by default), de-duplication by event key, 7-day cool-down, self, unreachable, no owner and ended-plan rules.
- Hooks in `services/risk.py` (create, update; bulk import skipped) and `services/incident.py` (create, update, so promotion from the external link is covered).
- Jobs: `job_owner_loop_scan` (06:30 UTC daily), `job_owner_loop_send` (every 2 minutes). Email `send_owner_request_email` in `services/email.py`.
- `GET/PATCH /api/v1/owner-loop/settings`; Settings tab Owner Follow-up.
- Tests: `tests/test_owner_loop_triggers.py` (17). Stray `owner-loop-batch1-owner-emails.patch` removed from the repo root.
- The Respond link goes to `/respond/<token>`, built in batch 3.

**3. Owner response page and risk team review (migration 080)**
- `owner_requests` gains answer, responder name and email, review status, reviewer, review time and note; `incidents.owner_target_date`.
- Public `GET/POST /api/v1/respond/{token}` (`routes/owner_respond.py`, `services/owner_respond.py`): one-time link, 410 when invalid, used or expired; honeypot; field validation (dates from the workspace's today up to 3 years, http/https links only, money with 2 decimals). Risk answers: accept the action, propose another, already done, not mine. Incident answers: acknowledge, update progress, resolved, not mine.
- Risk team: `GET /api/v1/owner-loop/responses`, `POST .../{id}/approve` and `.../reject`; page Owner Follow-up (`/owner-follow-up`, sidebar) for users with manage_risks or manage_incidents.
- Owner changes close the previous owner's queued email and open link; a new owner of a still-escalated risk is asked once.
- Batch 2 fixes: the send job re-checks the owner before sending, and counts a crashed send so one bad row cannot block the queue.
- Error log redacts link tokens in paths (`/respond/`, `/submissions/form/`). Incident panel shows the owner's target date.
- New `docs/SMARTRISK_V2_CHECKS.md`: build, test, browser and security checks (security section adapted from cloudflare/security-audit-skill), plus a lessons-learned log.
- Tests: `tests/test_owner_respond.py` (32); full suite 336 passed.

**4. Reminders, daily summary, Awaiting owner, Home count (migration 081)**
- `owner_requests.urgent` (High and Critical incidents) and `prev_token_hash` (the first link stays valid after a reminder). Existing high severity requests backfilled as urgent.
- `services/working_days.py`: Monday to Friday on the workspace's dates, no holidays yet.
- Urgent requests still go within 2 minutes. Everything else, and reminders, goes in one summary email per owner at 8 AM workspace time on working days (`job_owner_loop_summary`, hourly, `run_daily_summary`, `send_owner_summary_email`).
- No answer after 3 working days (1 for urgent): one reminder with a fresh link. No answer after the same again: status awaiting, no more emails.
- `GET /api/v1/owner-loop/awaiting`, `POST /api/v1/owner-loop/requests/{id}/close` (note required); Owner Follow-up gains the Awaiting owner tab (`?tab=awaiting`). Home shows a line with the count for users who can manage risks or incidents.
- Dark-mode title colour fixed on Submissions Inbox, Submission Links and Recycle Bin.
- Tests: `tests/test_owner_loop_reminders.py` (18); one batch 2 job test now expects the summary path; full suite 354 passed.

**5. Bounces, plan-ended pause, edge cases (migration 082)**
- `owner_requests.email_id` (Resend's id for the email that carried it) and new table `owner_email_bounces` (per workspace, RLS on, API roles revoked).
- Public `POST /api/v1/webhooks/resend` (`routes/webhooks.py`, `services/resend_webhook.py`): Svix signature checked by hand on the raw body (no new package), 5-minute timestamp window, refuses everything while `RESEND_WEBHOOK_SECRET` is blank. Permanent bounces, complaints and suppressed addresses move that address's open and queued requests to Awaiting owner ("Owner has no working email") and block the address. Temporary bounces and other emails are ignored. Idempotent.
- A blocked address is used again only when it is entered again for an owner on the owner list (`lookup.patch_lookups`).
- Plan ended: open links show "This workspace is not active at the moment" and reminders and moves to awaiting stop; both pick up after renewal. Queued requests are still closed as blocked_plan.
- Reminders re-read the owner's current email from the owner list (or go to the risk team if it is gone or blocked).
- Email senders now return Resend's id instead of True or False. The Awaiting owner tab text mentions bounced emails (`OwnerFollowUp.tsx`).
- Removed `owner-loop-batch4-reminders.patch` from the repo root.
- Tests: `tests/test_owner_loop_bounces.py` (10); full suite 364 passed.
- Batch 5b (follow-up patch): a new high severity incident sends one email (high severity, not also assigned), and an owner's answer closes their other live requests for the same record (`close_answered_siblings`); those links show "already used". 2 more tests, full suite 366 passed.
- Batch 5c (follow-up patch): Taxonomy save errors are visible from anywhere: owner emails are checked before saving, the bad field is marked, scrolled to and focused, the error shows in the "unsaved changes" banner and as a toast (`LookupEditor.tsx`, `UnsavedBanner.tsx`, `index.css`).
- Batch 6 (migration 083): owner answer bell in the top bar (new answers since the user last opened it, newest 20, opens the answer on Owner Follow-up), a count of answers waiting for review on Owner Follow-up in the sidebar, and a Home line. `GET /api/v1/owner-loop/bell`, `POST /api/v1/owner-loop/bell/seen` (`services/owner_respond.bell_feed`, `mark_bell_seen`); Home `owner_awaiting.review_risks` and `review_incidents`. Owner Follow-up opens an answer from `?open=<id>`. Tests: `tests/test_owner_loop_bell.py` (7); full suite 373 passed.
- Batch 6b (follow-up patch): risk and incident side panels show owner answers waiting for review (`owner_respond.pending_answers`, `owner_answers` on both context responses, `components/ownerLoop/PendingOwnerAnswers.tsx`); the review window picks the owner's suggested owner in advance when it is on the owner list (`OwnerResponseItem.suggested_owner`).
- Batch 6c (follow-up patch): an Awaiting owner item with no working email takes the owner's email in its window (`POST /api/v1/owner-loop/requests/{id}/owner-email`, manage_settings plus the record type's permission, `owner_respond.set_owner_email`). The email goes on the owner list, its bounce is cleared, and that owner's unreachable items are queued again (urgent within minutes, the rest at 8 AM). Tests: `tests/test_owner_loop_email_fix.py` (6).
- Batch 6d (follow-up patch): the top bar sits above sticky table headers (z-index 30, was 5), so the bell list and the user menu no longer open under a table header (`index.css`).

**Batches left:** none. Next: the click-by-click test script.

**Incomplete:** run `backend/alembic/versions/sql/078_owner_emails.sql`, `079_owner_requests.sql`, `080_owner_responses.sql`, `081_owner_reminders.sql` and `082_owner_bounces.sql` and `083_owner_answer_bell.sql` in Supabase (staging, then production after main deploys). In Resend, add a webhook to `<API URL>/api/v1/webhooks/resend` (events: email.bounced, email.complained, email.suppressed) and put its signing secret in `RESEND_WEBHOOK_SECRET` on Render (staging, then production).

---

### Session 34: November 30, 2026, Analytics Health and Pressure Score Cards, Wizard Panel Width

Built on staging 1ced9b7 from partner Eddu's note "Analytics score cards: Health and Pressure, what to fix" (29 November 2026). The note confirmed both formulas are right; only labels and display changed. The user asked Claude to push both commits to staging.

**Completed:**

**1. Onboarding wizard panel width (1ced9b7)**
- `frontend/src/index.css`: `.wiz-panel` max width 560px to 920px; `.wiz-content` padding 2.5rem 2rem at 1180px and below.

**2. Health and Pressure score cards (7b4ecfd, notes in `fixes/analytics-score-cards-labels.md`)**
- Backend (`services/dashboard.py`, `schemas/dashboard.py`): each `ScoreComponent` returns `contribution` (points after rescaled weights, half up to 1 decimal) and `detail` (what sits behind it). Health returns `status_note` ("Monitoring before the appetite cap"), `cap_note` (score not changed), `score_exact` and `dropped_note`. Pressure returns `backlog`, `backlog_text` ("9 of 18 (5 undecided, 4 past target)", overlap shown as "in both"), `score_exact`, `dropped_note` and `few_incidents_note` (1 to 4 open, `FEW_OPEN_INCIDENTS = 5`).
- Pressure part "Open incident load" renamed "Overdue incidents" (weights unchanged). Help text updated, and says the appetite cap never changes the score.
- `OverviewTab.tsx` and `ScoreBars` in `analytics/shared.tsx`: Health shows "59 · At Risk (Monitoring before the appetite cap)", Caps status and Missing data why lines; each part shows "adds N" and its detail, with a "Parts add up to" line. Pressure shows Overdue incidents, Risks past target date and Decision backlog rows, the few-incidents note, and Controls evidenced and Top owner under "Not counted in the score". No new CSS classes.

**3. User limit per workspace 25 to 5 (notes in `fixes/user-limit-5.md`)**
- Migration 077 (`sql/077_user_limit_5.sql` and `_down.sql`): `tenants.max_users` default 5, and workspaces still on 25 move to 5. Custom limits set in the admin panel are kept. The user confirmed no workspace has more than 5 active members.
- `core/config.py` `MAX_USERS` 5 and `utils/constants.ts` `MAX_USERS` 5. New workspaces take `settings.MAX_USERS` in `services/onboarding.py`. The hardcoded 25 fallbacks in `services/settings.py` and `pages/Users.tsx` now use the constant. `test_join.py` helper default 5. `SMARTRISK_V2_SETUP.md` references updated.
- Enforcement unchanged: `services/user.py` (invite, reactivate) and `services/join.py` (approve) already block at `tenant.max_users`.

**Migrations:** 077 (user limit 5). Alembic head is 077.

**Files changed this session:** `frontend/src/index.css` (1ced9b7); `backend/app/schemas/dashboard.py`, `backend/app/services/dashboard.py`, `backend/app/services/help_registry.py`, `backend/tests/test_dashboard_analytics.py`, `frontend/src/types/dashboard.ts`, `frontend/src/components/analytics/shared.tsx`, `frontend/src/components/analytics/OverviewTab.tsx` (7b4ecfd).

**Checks (sandbox, fresh checkout of 1ced9b7):** 280 pytest pass on PostgreSQL 16 (2 new), ruff 0.8.0 clean, npm ci, lint (0 errors), tsc and build pass. The score cards were not checked in a browser.

**Incomplete (first tasks next session):**
1. Check Analytics, Overview on staging: the cap line, "adds N" per part, the "Parts add up to" line, the renamed Pressure rows, the backlog split and the few-incidents note (steps 1 to 4 in `fixes/analytics-score-cards-labels.md`).
2. Check the wider wizard panel at 1280px and 1024px.
3. Run `backend/alembic/versions/sql/077_user_limit_5.sql` in the Supabase SQL editor, then check a new workspace shows `/5` on Users and Invite disables at 5 active users.

---

### Session 33: November 27, 2026, Onboarding Redesign (Setup Status, 3-Step Wizard, Profile, Join by Domain, Suggested Appetite)

Built on staging 7d97d38 from partner Eddu's onboarding pack (7 screens and build notes). Delivered as 7 patches in `fixes/`, applied in this order. Claude did not commit or push.

1. `onboarding-batch1-setup-status.patch`
2. `onboarding-batch2-names-appetite-audit.patch`
3. `onboarding-batch3-wizard-draft.patch`
4. `onboarding-batch3-fix-rls-sectors.patch`
5. `onboarding-batch4-profile-photo.patch`
6. `onboarding-batch5-join-by-domain.patch`
7. `onboarding-batch6-suggested-appetite.patch`

**Completed:**

**1. Setup status (batch 1)**
- `home.build_setup` returns the steps, done count and one percent for the whole workspace. The frontend no longer works it out (`setupProgress` removed from `links.ts`).
- Steps: workspace, matrix (done once non-blank categories are saved), appetite, first risk, first incident, team. Admin-only steps show to others with an admin note.
- A "Setup status" pill in the top bar opens `SetupStatusPanel`. `GetStartedDrawer` is deleted. New Ready screen at `/workspaces/ready`.

**2. First and last name, appetite audit (batch 2)**
- Migration 072: `accounts.first_name` and `last_name`, backfilled from `name` (split at the first space). `name` is kept and still written.
- `services/account_name.py` is the only place names are written. Sign-up takes first and last name (last name required) and still accepts the old single `name`. Google uses given and family name.
- Home greets by `first_name`. Appetite set, change and delete write Audit Log rows (module Settings).

**3. 3-step setup wizard with a server draft (batch 3 and its fix)**
- Migration 073: `onboarding_drafts`, one row per account (step 1 to 3, answers as JSON). Each step saves, so setup resumes on any device. Drafts untouched for 30 days are purged by the daily clean-up. `Finance` workspaces moved to `Other Financial Services`.
- Migration 074: RLS on `onboarding_drafts`, no access for `anon` and `authenticated` (073 had missed it).
- Endpoints: `GET /onboarding/options`, `GET` and `PUT /onboarding/draft`, `POST /onboarding/finish`, signed-in account only. Finish creates the workspace, categories (replacing the defaults) and thresholds in one transaction, then deletes the draft. A second Finish gets 404.
- One sector list of 10 in `services/onboarding.py`, used by the wizard and Settings (Industry is now Sector). Healthcare removed. A legacy value stays selectable in Settings.
- `create_workspace` moved into the service, so `POST /workspaces` and Finish check the workspace limit in one place.

**4. My profile and photo (batch 4)**
- Migration 075: `accounts.avatar_url`. `GET` and `PATCH /me`, `POST` and `DELETE /me/photo`.
- Photos go in the `workspace-logos` bucket under `avatars/<account id>/` through the shared `upload_image`. The weekly orphan sweep now also keeps files an account points at.
- The top bar, sidebar, Users page and Home hero show the photo, else initials from first and last name. The menu gains My profile. Settings shows in the menu only with `manage_settings`.
- The Risk Brief greets the reader by their saved first name.

**5. Join by email domain (batch 5)**
- Migration 076: `tenants.join_domain` and `join_requests` (RLS locked down).
- An Admin (`manage_settings`) switches it on in Users. It always uses the Admin's own sign-in domain, and personal email domains are refused. Off by default.
- Newcomers with that domain see the workspace on setup step 1 and ask to join. The Admin approves as Analyst or Manager (never Admin, user limit applies) or declines. All steps are audited.
- 18 unused wizard CSS classes removed.

**6. SmartRisk suggested appetite (batch 6)**
- `SECTOR_SUGGESTIONS` (10 sectors, from Eddu's "SmartRisk suggested appetite thresholds by sector", November 2026). Picking a sector pre-fills its categories, and step 3 starts each one at its suggested threshold. Categories the user adds start at 13.
- "SmartRisk suggested" banner, per-row hint and Reset to suggested. The guide PDF is served from `frontend/public/docs/` and linked in setup and in Settings, Risk Appetite.

**Migrations:** 072 to 076, hand-written SQL with down files. Alembic head is now 076. Each must run in Supabase before the backend deploys.

**Files changed this session:** see the File tables in each `fixes/onboarding-batch*.md`.

**Checks (sandbox, fresh checkout of 7d97d38 with all 7 patches):** 278 pytest pass on PostgreSQL 16, ruff 0.8.0 clean, tsc, lint (0 errors) and build pass. Each migration upgraded, downgraded and upgraded again, and its SQL ran twice. Browser runs passed for sign-up, the wizard (with resume after reload), Ready at 50%, My profile, join by domain (ask, approve, open), and suggested appetite.

**Incomplete (first tasks next session):**
1. Run SQL 072 to 076 in Supabase (staging, then production) before each backend deploy, and run the checks in each notes file.
2. Test what the sandbox could not: logo and photo upload to Supabase storage, Google sign-in with given and family name, and a real Risk Brief email.
3. Join requests send no emails yet (Admin on a new request, newcomer on approval). Add them.
4. Category notes under each appetite row (mock 04) need text from Eddu for the Technology, Government and Energy categories.
5. Sign-up does not verify email ownership. Join by domain relies on Admin approval for now.

---

### Session 31: November 16 to 17, 2026, Analytics Paging, Risk Evidence Upload, Workspace Clock, Public Incident Form

Built on staging 532eea3. Delivered as 4 patches, applied in this order. Claude did not commit or push.

**Completed:**

**1. Analytics paging, app-font pick lists, incident owner from Taxonomy (`analytics-paging-picklist.patch`)**
- The Correlation tables and the Activity feed page at 10 rows (`hooks/usePaged.ts`, `Pager` in `analytics/shared.tsx`, `ANALYTICS_PAGE_SIZE`).
- New `components/ui/PickList.tsx`, a searchable list drawn by the app, because a native select popup cannot load Inter. It is used for incident Related risk and Owner.
- The incident Owner comes from Taxonomy "Dept/Risk Owner" only. A legacy value is kept and shown as "(not in Taxonomy)".
- The owner delete check counts active incidents (`assigned_to`) as well as risks, and `patch_lookups` now enforces it (422). `GET /lookups/usage` returns `count`, `risks` and `incidents`.
- Checks: 117 pytest pass (6 new), ruff clean, lint (0 errors) and build pass, PickList and Pager checked in Playwright.

**2. Risk evidence upload and preview (`risk-evidence-upload.patch`, migration 066)**
- `066_risk_evidence` adds 6 nullable `evidence_*` columns to `risks`. `066_risk_evidence_bucket_supabase.sql` (Supabase only) creates the private bucket `risk-evidence` (10 MB, PDF, PNG, JPEG and WebP).
- `POST` and `DELETE /risks/{id}/evidence` need `manage_risks`. `GET /risks/{id}/evidence/link` gives any risk-module member a 60-second signed link. The file type is checked from its first bytes, and there is one document per risk.
- `risk_status.is_evidenced` now also needs a document on file. Existing evidenced controls show as Unevidenced until a file is attached.
- The recycle bin keeps the file, restore reattaches it, and delete forever and the 30-day purge remove it. Each upload and removal writes an audit entry.
- Frontend: `EvidenceField`, `EvidencePreviewModal`, a document line in the risk panel, and `pl-evd-` CSS.
- Checks: 123 pytest pass (11 new), migration round trip 065 to 066 passes, the SQL is safe to rerun, ruff clean, lint and build pass. Real Supabase Storage was not tested.

**3. Form scroll, workspace clock, incident link, no future dates (`form-scroll-greeting-tz-dates.patch`)**
- The risk form no longer scrolls into a blank area. Cause: the evidence field's hidden `sr-only` input (absolutely positioned) was placed against the page, because `.content` had no `position`. `.content` now has `position: relative`.
- New `services/clock.py` is the one workspace clock. `GET /home` returns `timezone`, `local_date` and `day_part`. Home uses them instead of the device clock, and the brief email greeting uses the same function. The bands are morning 00:00 to 11:59, afternoon 12:00 to 16:59 and evening 17:00 to 23:59. Saving Settings refreshes Home.
- The public incident link header is solid Navy.
- On the department link (`/submit/:token`), "Something that already happened" keeps the warning banner, hides the risk questions and shows an "Open the incident form" button. `incident_form_path` comes from the backend and is null when the incident module is off.
- Future dates are blocked on screen and in the backend: risk `logged_at` and `control_last_tested`, incident `reported_at` and `incident_dt`, and the public incident `date_reported` and `incident_date`. The backend compares against the latest date anywhere on Earth (UTC+14). Target dates and token expiry stay open. The risk form's default "Date logged" now uses the device's local date.
- Checks: 150 pytest pass (21 new), lint (0 errors) and build pass. The department link and the scroll fix were checked in a headless browser.

**4. Public incident form in the Pulse skin (`public-incident-form-skin.patch`)**
- `/external/incident` was rebuilt from the partner's mockup with pl- classes and a new `pl-ext-` section in `index.css`.
- New `GET /external/severity/{id}` returns the workspace's severity levels with criteria text. It is read-only and falls back to the defaults without seeding. A submit with a severity outside that list gets a 422.
- Public submissions take `title` and `impact_confidence`. On approval they carry over `title`, `impact_confidence` and `incident_dt` (date and time). The date and time were dropped before.

**5. Public form subtitle (follow-up commit on staging, after ed4a030)**
- The hardcoded "Risk & Compliance" line under the workspace name is gone. The department link shows the link's department (e.g. Finance), and the incident form shows only the workspace name. Frontend only: `src/pages/ExternalSubmit.tsx`, `src/pages/ExternalIncident.tsx`.
- Claude committed and pushed this fix to staging at the user's request.
- Checks: 157 pytest pass (7 new), lint (0 errors) and build pass. The page was checked at desktop and phone width in a headless browser.

**Migrations:** 066 (`066_risk_evidence`), so the alembic head is 066. Supabase also needs `066_risk_evidence_bucket_supabase.sql`.

**Files changed this session:**

Backend: `alembic/versions/066_risk_evidence.py` (new), `alembic/versions/sql/066_risk_evidence.sql`, `066_risk_evidence_down.sql`, `066_risk_evidence_bucket_supabase.sql` (new), `app/api/v1/routes/external.py`, `app/api/v1/routes/lookup.py`, `app/api/v1/routes/risks.py`, `app/models/risk.py`, `app/schemas/external.py`, `app/schemas/home.py`, `app/schemas/incident.py`, `app/schemas/risk.py`, `app/schemas/submission.py`, `app/services/brief.py`, `app/services/clock.py` (new), `app/services/dashboard.py`, `app/services/evidence.py` (new), `app/services/external.py`, `app/services/help_registry.py`, `app/services/home.py`, `app/services/incident_severity.py`, `app/services/lookup.py`, `app/services/pdf_report.py`, `app/services/pptx_report.py`, `app/services/recycle.py`, `app/services/report.py`, `app/services/risk.py`, `app/services/risk_status.py`, `app/services/submission.py`, `tests/test_external_incident_form.py` (new), `tests/test_lookup_owner_usage.py` (new), `tests/test_risk_evidence.py` (new), `tests/test_submit_incident_link.py` (new), `tests/test_ui_step7_reports.py`, `tests/test_workspace_clock.py` (new)

Frontend: `src/components/analytics/ActivityTab.tsx`, `src/components/analytics/CorrelationTab.tsx`, `src/components/analytics/shared.tsx`, `src/components/home/SkyHero.tsx`, `src/components/home/links.ts`, `src/components/incidents/IncidentForm.tsx`, `src/components/risks/EvidenceField.tsx` (new), `src/components/risks/EvidencePreviewModal.tsx` (new), `src/components/risks/RiskForm.tsx`, `src/components/risks/RiskPanel.tsx`, `src/components/settings/LookupEditor.tsx`, `src/components/ui/PickList.tsx` (new), `src/hooks/usePaged.ts` (new), `src/hooks/useSettings.ts`, `src/index.css`, `src/pages/ExternalIncident.tsx`, `src/pages/ExternalSubmit.tsx`, `src/pages/Home.tsx`, `src/pages/RiskFormPage.tsx`, `src/services/lookups.ts`, `src/services/risks.ts`, `src/types/home.ts`, `src/types/risk.ts`, `src/utils/constants.ts`, `src/utils/evidence.ts` (new), `src/utils/incidentDisplay.ts`, `src/utils/riskForm.ts`

Docs: `docs/SMARTRISK_V2_BUILD.md`, `docs/SMARTRISK_V2_DECISIONS.md`, `docs/session_archive.md`

**Status:** All 4 patches checked together on a fresh checkout of 532eea3 (157 pytest pass, lint 0 errors, build passes). The user pushed them to staging in ed4a030. The subtitle fix (item 5) followed as a separate commit.

**Incomplete (first tasks next session):**
1. On Supabase staging, run `066_risk_evidence.sql`, then `066_risk_evidence_bucket_supabase.sql`, and check that the `risk-evidence` bucket is private. Then run the real upload test in `risk-evidence-upload.md` (add, preview, replace, remove, bin restore, purge, Analyst preview).
2. On staging, set a workspace to America/Chicago and check the Home greeting and date, then send a test brief and check its greeting.
3. Run the future-date query in `form-scroll-greeting-tz-dates.md` on staging and production data. Fix any rows it lists, or tell their owners, because editing them now asks for a valid date.
4. Test the public incident link end to end: workspace severity levels show, submit with a title, time and confidence, approve, then check the incident.
5. Reskin the public risk form (`/external/risk`) when the partner sends its design. It still uses the old `ext-` styles.
6. Carried from Session 30 and not confirmed this session: the Ask Pulse checks ("add", "add a risk", "export"), the 5-band AI status check, and adding `ADMIN_JWT_SECRET` to `.github/workflows/ci.yml` (still missing).

---

### Session 30: November 15 to 16, 2026, Partner UI Fixes, Ask Pulse Stage 1, AI Status From the Matrix

Built on staging 0354ca2. Everything was delivered as patches in this order. Claude did not commit or push.

**Completed:**

**1. Partner UI corrections (`ui-fixes-1-3.patch`, 11 frontend files)**
- The Home greeting reads "<org>'s risk posture is <status>" in bold. `<org>` is `tenants.workspace_settings.organization`, falling back to the workspace name.
- The email is no longer shown in the sidebar profile or the topbar menu. They show `first_name` from the Home data, or "My account".
- The plan value `PAID` is shown as PRO through `planLabel()` and `PLAN_LABELS` in `src/utils/constants.ts`, in WorkspacePicker, Users and Settings too. This is a label only: the stored value stays `PAID`, with no migration.
- New class `.pl-stat.pl-stat-solid` (white, with a dark-mode rule on `var(--pl-bg-card)`) is used on the Overview, Incidents and Trends stat cards.
- Checks: npm ci, lint (0 errors, 2 existing warnings) and build pass.

**2. Ask Pulse stage 1 (`ask-pulse-stage1.patch`, the partner's patch corrected)**
- The partner wrote it on main 8a7e872. It was rebased onto staging.
- Fixes: an Analytics help entry was added (47 entries, up from 18), the add-risk and incident-workflow entries point to `/risks/new` and `/incidents/new`, `HELP_REPORT_EMAIL` is blanked in `backend/conftest.py`, inline styles in `Help.tsx` moved to `index.css`, and an em dash was removed.
- Checks: 102 pytest pass on a fresh PostgreSQL 16 database (the partner's original had 1 failure). Pinned ruff 0.8.0 is clean on the changed files. Frontend lint and build pass.

**3. AI insight status from the workspace matrix (`ai-status-matrix.patch`)**
- `risk_status.ai_status` and `ai_status_thresholds` work out Escalate, Monitor, Review and Stable from band position (`level_index`) and the matrix's own band minimums, never from band names. The help registry uses the same functions.
- Removed `AI_STATUS_ESCALATE_MIN`, `AI_STATUS_MONITOR_MIN` and `_derive_status` from `ai_risk.py`.
- The 3 existing ruff errors were fixed (admin_panel E712, pptx_report E731, report F541), so `ruff check .` is fully clean.
- `ADMIN_PERMS` moved from `Help.tsx` to `src/utils/permissions.ts`.
- Checks: 110 pytest pass, ruff clean, migrations round trip, lint and build pass.

**4. Top two bands escalate on 5-band matrices (`ai-status-5band-top-two.patch`, add-on to 3)**
- New `ai_escalate_index(bands)`: on 5 bands, Critical and Extreme (17 and up) escalate, High monitors and Medium reviews. Other band counts are unchanged. The help text reads "Critical or Extreme".
- The regenerated `ai-status-matrix.patch` already contains this change. The add-on is only for a tree that has the first version of patch 3.
- Checks: 111 pytest pass, ruff clean.

**5. Ask Pulse short queries (`ask-pulse-short-queries.patch`, frontend only)**
- Cause: `src/utils/helpSearch.ts` dropped add, new, change, changing, edit, update, set and setup as filler words. So "add" found nothing and "add a risk" searched only for "risk".
- Fix: these words are kept as search terms, with synonyms (add, create, new, record; change, edit, update, modify; set and setup to settings).
- New `frontend/tests/helpSearch.test.ts` (5 node:test cases) and the npm script `test:search`. It needs Node 23.6 or later, so it is not in CI (CI runs Node 20).
- Checks: 5 of 5 pass (4 fail on the old code), lint and build pass, 111 backend pytest pass.

**Migrations:** none.

**Files changed this session:**

Backend: `app/api/v1/routes/help.py`, `app/core/config.py`, `app/main.py`, `app/scheduler/jobs.py`, `app/schemas/help.py`, `app/services/ask_pulse.py`, `app/services/email.py`, `app/services/help_registry.py`, `app/services/ai_risk.py`, `app/services/risk_status.py`, `app/services/admin_panel.py`, `app/services/pptx_report.py`, `app/services/report.py`, `conftest.py`, `tests/test_ai_status.py` (new), `tests/test_help_coverage.py`, `tests/test_help_registry.py`

Frontend: `src/components/analytics/IncidentsTab.tsx`, `src/components/analytics/OverviewTab.tsx`, `src/components/analytics/TrendsTab.tsx`, `src/components/layout/Sidebar.tsx`, `src/components/layout/Topbar.tsx`, `src/components/help/AskPulse.tsx`, `src/pages/Home.tsx`, `src/pages/Settings.tsx`, `src/pages/Users.tsx`, `src/pages/WorkspacePicker.tsx`, `src/pages/Help.tsx`, `src/types/help.ts`, `src/utils/constants.ts`, `src/utils/helpSearch.ts`, `src/utils/permissions.ts`, `src/index.css`, `tests/helpSearch.test.ts` (new), `package.json`

Docs: `docs/SMARTRISK_V2_BUILD.md`, `docs/SMARTRISK_V2_DECISIONS.md`, `docs/session_archive.md` (new)

**Status:** All 5 patches delivered. The user applied patches 1 to 3 locally. Patches 4 and 5 and this docs patch are still to be applied, then everything is pushed to staging.

**Incomplete (first tasks next session):**
1. Apply `ai-status-5band-top-two.patch` (if not yet applied) and `ask-pulse-short-queries.patch`, run `pytest`, `ruff check .`, `npm run test:search`, `npm run lint` and `npm run build`, then push everything to staging.
2. Check Ask Pulse on staging: "add", "add a risk", "How do I add a risk?" and "export" should each show the matching entry first.
3. On a 5-band workspace, generate AI insights for a Critical risk (expect Escalate) and a High risk (expect Monitor).
4. Partner: send the 48-topic Ask Pulse document, then build Ask Pulse stage 2 (redesigned UI).
5. Get Started step 1 still says "risk exposure index". Reword it.
6. `.github/workflows/ci.yml` does not set `ADMIN_JWT_SECRET`, which the backend tests need. Add it to the CI env.

---

### Session 29: November 13 to 14, 2026, Pulse UI Redesign Rollout (Steps 1 to 7)

The partner's UI pack (pl- tokens and 13 screens) was built in 7 steps, each delivered as a patch with a notes file, then pushed by the user.

**Completed:**
- **Step 1, CSS foundation (staging 1728987):** pl- tokens and components added to `index.css` as a new section, mapped onto the workspace theme variables. One-time CSS scripts removed.
- **Step 2, app shell (f969a1a):** sidebar and top bar restyled.
- **Step 3, Analytics (24ac521):** new `/analytics` page with Overview, Correlation, Trends, Incidents and Activity tabs. Migration 062 (`062_snapshot_health_pressure`).
- **Step 4, Home (16ab812):** `GET /api/v1/home`. Home replaces the dashboard at `/`, with a verdict hero, tiles, next actions, brief, tour and first-time setup.
- **Step 5, Risk Register (eeac009):** migration 063 adds `risks.title`. New `GET /risks/views`, `POST /risks/score-preview` and `GET /risks/{id}/context`. Register rewritten with quick views, `RiskPanel`, and a full-page form at `/risks/new` and `/risks/:id/edit`. The Add, Edit and Detail modals and StatCards were deleted. Residual and appetite are shown as whole numbers, rounded half up in the backend (`int(v + 0.5)`).
- **Step 6, Incidents (9a8db06, then 1c84c92 removed a stray file):** migration 064 sets the stages New, Triaged, Investigating, Remediating, Resolved, Closed (Open becomes Triaged, In Progress becomes Investigating, Under Review becomes Remediating). New `services/incident_status.py`, `GET /incidents/views`, `GET /incidents/{id}/context` and `POST /incidents/target-preview`. List rewritten with `IncidentPanel` and `IncidentFormPage` at `/incidents/new` and `/incidents/:id/edit`. The open panel is kept in the `?incident=` URL. AI page insights are rendered as text, not HTML. Security fix: recycle bin restore and purge now need `manage_risks` or `manage_incidents`. The user tested it on November 14.
- **Step 7, Report Builder (0354ca2):** new sections appetite-breaches, decisions-needed and control-evidence in `report.py` `BLOCK_REGISTRY`, PDF and PPTX. Migration 065 `report_drafts` (one draft per tenant and account) with `GET`, `PUT` and `DELETE /reports/draft`. Security fix: `print_reports` is now required on export, email and template writes. One-screen builder with `utils/reportPresets.ts`, `hooks/useConfirm.ts`, `ReportDetails`, `ReportModals` and pl-rb- CSS.

**Migrations:** 062, 063, 064, 065 (alembic head is 065).

**Deferred from the pack:** Register: bulk owner and decision, action owner, AI accept and dismiss, suggested incident link, next-ID tag, likelihood and impact word labels. Incidents: draft, next-ID tag, AI accept and dismiss, owner-notified line. The old rb- CSS is still in `index.css` and can be removed.

**Status:** Complete and pushed to staging (0354ca2).

---

### Session 28: November 9, 2026, AI Brief Residual Bands

**Completed:**

**AI brief (daily, weekly, monthly, quarterly email)**
- Root cause confirmed: `services_brief.py` `_risk_to_dict` read `Risk.level`, which `services_risk.py` `_score` bands from inherent severity (likelihood x impact) before controls. Every High/Critical count, table, outreach line, preheader and subject used the inherent band.
- The brief now bands each risk from its residual score.
- High/Critical and Critical are decided by band position (`is_elevated_index`, top 2 bands, and the top band), not by the literal names. Renamed bands and the fifth band are now counted. Email text, the High/Critical heading and the subject use the workspace band names.
- Email badge colours come from a backend `tone` field (high, medium, low) on `BriefTableRow`. `BriefPayload` gained `elevated_label` and `top_band_label`.
- Daily snapshot band crossings compare band positions recomputed from the stored residuals on the current matrix, so old snapshots that stored the inherent label do not raise false crossings.

**One band rule (`services_risk_status.py`)**
- Added `band_for_score`, `band_labels`, `band_count`, `elevated_min_index`, `is_elevated_index`, `elevated_phrase`, `residual_max`.
- `services_risk.py` `_score` and the `_band_labels`, `_elevated_phrase`, `_residual_max` helpers in `services_report.py` now delegate to them. Inherent levels are unchanged.

**Other brief flaws fixed**
- Weekly overdue reviews, biweekly accountability and outreach used a hardcoded 30 days instead of `brief_stale_threshold`.
- Four copies of the overdue action check replaced by `risk_status.is_past_target`.
- Brief health score divided by a fixed 25. It now uses `likelihood_scale x impact_scale`.

**Verification:** ruff shows no new warnings on the changed files, all files compile, and a smoke test with renamed 4-band and 5-band configs gave the expected bands, counts, heading and subject. `git apply --check` passes on staging 76c57b2. pytest (needs PostgreSQL) and `tsc --noEmit` were not run.

**Migrations:** none.

**Files changed this session (in `brief-residual-band.patch`):**

Backend: `services_risk_status.py`, `services_risk.py`, `services_report.py`, `services_brief.py`, `services_snapshot.py`, `services_email.py`, `schemas_brief.py`

Frontend: `types_brief.ts`

**Status:** Applied and pushed to staging in commit 2f3f294 (November 9, 2026).

**Incomplete (first tasks next session):**
1. Done: the patch is in staging 2f3f294. Still to do: send a test brief and confirm risks with strong controls no longer show as High/Critical.
2. Partner review: in a 5-band workspace "elevated" is the top 2 bands (band 3 is not flagged). If the partner wants band 3 included, change `elevated_min_index` only; it also changes the register `is_elevated` flag and reports.
3. Residual formula confirmation with partner is still open. The brief bands now depend on it.

---

### Session 27: October 14 to 19, 2026, Unified Product, Report Export, Access Security, Theming

**Completed:**

**Dashboard AI**
- Executive Intelligence brief no longer invents organisation or company names. Rule added to the `ai_unified.py` system prompt.

**Report builder**
- CC field on Send Report by Email (max 5, validated on frontend and backend, To address removed from CC).
- Risk and Incident Correlation block: backend compute (`report.py`), AI facts (`report_facts.py`), AI evidence and guard rules (`ai_report.py`), PDF renderer (`pdf_report.py`), frontend preview (`ReportPreview.tsx`), block selector entry.
- PowerPoint export alongside PDF (`pptx_report.py`, python-pptx 1.0.2). Export route returns `file_base64`, `file_name`, `mime_type`. New PowerPoint button on Report Builder.
- PDF cover template fix: page 1 template chosen by `has_cover`.
- Registry parity test (`tests/test_export_registries.py`): every PDF renderer has a PPTX renderer.

**Unified-only product**
- Migration 059: `tenants.modules` set to `{risk,incident}` for all rows and as the column default. `DEFAULT_MODULES` and the model default updated. Wizard store entry updated.
- Founder Panel can no longer change modules: the `AdminWorkspaceUpdate` validator accepts only both, and the drawer shows modules read-only.

**API docs fix**
- `routes/external.py`: removed `from __future__ import annotations`, which broke `/api/docs` with a ForwardRef UUID error under slowapi.

**Settings security**
- Save settings, set PIN and upload logo now require `manage_settings` (Owner).
- Logo upload: PNG, JPEG or WebP detected from file bytes, 2 MB cap, per-workspace random path. `logo_url` must point into the `workspace-logos` bucket. Old logo deleted only after save. Removing a logo now saves.
- Settings GET: members without `manage_settings` get blank alert and brief recipients and AI policy text. Permission fields are hidden unless the member also has `manage_users`.
- Color and theme values validated on the backend.

**User management security**
- Nobody can change access for, deactivate or remove their own account.
- Only Admins (Owner role) can act on another Admin, grant the Admin role, or grant Manage Settings or Manage Users.
- The last Admin cannot be demoted. Unknown permission keys are rejected. Roles are validated.
- Users page now uses backend effective permissions and a new `GET /api/v1/users/role-permissions` endpoint instead of a hardcoded table that was wrong for Analysts.

**Google sign-in and password reset**
- Google sign-in refused when `GOOGLE_CLIENT_ID` is missing (previously the app check was skipped).
- Forgot password now emails passwordless accounts a "Set your SmartRisk Pulse password" email.
- Login and register messages point Google users to the right action. `last_login` recorded on Google sign-in. Name fallback via the Google profile endpoint.
- Reset links work once (the token carries `token_version`).

**Workspace colors and theme**
- Color helpers in `utils/brand.ts`: hex validation, contrast check, default constants, `--accent-rgb`, and cached colors to stop the flash of default colors on load (cleared on logout).
- Settings: invalid colors blocked on save, readability warnings, Restore default colors button, Reset renamed Discard changes.
- `apply_brand_vars.py` (102 replacements): hardcoded teal and navy in in-app rules now use variables. New `--primary-strong` and `--accent-strong` via `color-mix`.
- `apply_dark_text.py`: `--accent-text` makes accent-colored text light in dark mode.
- Risk register, incidents and Users page inline colors moved to classes.
- Theme: the header switch is each person's choice, the workspace Mode is only the default, and "auto" is resolved in code to light or dark.

**Docs**
- Google sign-in check guide created as a doc for the team.

**Files changed this session (49, plus 1 migration):**

Backend: `alembic/versions/059_unified_modules.py` (new, name as created), `app/services/ai_unified.py`, `app/schemas/report.py`, `app/api/v1/routes/reports.py`, `app/services/email.py`, `app/models/tenant.py`, `app/core/config.py`, `app/services/report.py`, `app/api/v1/routes/external.py`, `app/services/report_facts.py`, `app/services/ai_report.py`, `app/services/pdf_report.py`, `app/services/pptx_report.py` (new), `requirements.txt`, `tests/test_export_registries.py` (new), `app/schemas/admin.py`, `app/api/v1/routes/settings.py`, `app/services/settings.py`, `app/schemas/settings.py`, `app/services/auth.py`, `app/core/security.py`, `app/schemas/user.py`, `app/services/user.py`, `app/api/v1/routes/users.py`

Frontend: `src/utils/validation.ts`, `src/pages/ReportBuilder.tsx`, `src/hooks/useReports.ts`, `src/services/reports.ts`, `src/types/report.ts`, `src/components/reports/BlockSelector.tsx`, `src/components/reports/ReportPreview.tsx`, `src/pages/CreateWorkspace.tsx`, `src/pages/Login.tsx` and `src/pages/Register.tsx` (redesign dropped in), `src/utils/brand.ts`, `src/components/settings/WorkspaceSettings.tsx`, `src/store/uiStore.ts`, `src/hooks/useSettings.ts`, `src/hooks/useAuth.ts`, `src/App.tsx`, `src/components/risks/RiskTable.tsx`, `src/components/risks/StatCards.tsx`, `src/pages/Incidents.tsx`, `src/hooks/useUsers.ts`, `src/pages/Users.tsx`, `src/index.css`

Admin: `admin/src/pages/Workspaces.tsx`

Data: one-off `UPDATE tenants SET modules = ARRAY['risk','incident']` (Supabase SQL editor, mirrored in migration 059)

Docs: `SMARTRISK_V2_DECISIONS.md` (17 entries appended), `SMARTRISK_V2_SETUP.md` (section 35 appended)

**Status:** Complete in code. The checks below are carried over.

**Carried over (do these first next session, after the Session 26 list):**
1. Confirm `alembic heads` shows `059` after applying it, and that production, staging and local all have 057, 058 and 059.
2. Confirm `apply_dark_text.py` was run, and check dark mode on the incident drawer, Settings, modals and dashboard.
3. Test the theme fix: header choice survives reload and settings saves; Auto follows the OS.
4. Test Restore default colors, Discard changes, and no color flash on reload or after logout.
5. Test settings trimming as an Analyst (recipients and AI policy blank) and as an Owner.
6. Test Users page guards (self-promotion, Admin grants, last Admin) and that Analyst defaults show Manage Incidents and Review and Resolve ticked.
7. Check the incidents trend chart renders with `fill="var(--primary)"`.
8. If `tests/test_auth.py` calls `create_reset_token` with two arguments, add the version argument. Add `GOOGLE_CLIENT_ID` to the CI test environment if any test calls `google_auth`.
9. Re-upload to the project: every file listed above, plus `SMARTRISK_V2_BUILD.md` and `SMARTRISK_V2_SETUP.md`. The project's `reports/ReportPreview.tsx` is an old `ReportBuilder.tsx`; replace it with the real file.

**Open decisions:**
- Report colors: should the PDF and PowerPoint stay SmartRisk branded or follow the workspace colors?
- Recording how each account was created (`auth_provider` column, migration needed). The user is handling this on the backend side.
- Session 26 item 7 (the two remaining gradients) overlaps with the color work: decide alongside report colors.

**Next session starts with:**
1. Read SMARTRISK_V2_SETUP.md, SMARTRISK_V2_DECISIONS.md, then this file.
2. Migrations 057, 058 and 059 on every database.
3. Session 26 carried-over items 2 to 10.
4. Session 27 carried-over items above.
5. Inline navy text on pages not read this session (dashboard sections) moved to classes, so dark mode applies.
6. Optional cleanup: remove the now-unused `[data-theme="auto"]` rules from `index.css`.

---

### Session 26: October 2 to 8, 2026, Control Effectiveness Scale, Trend Axis, Triage Fix

**Completed:**

**Control effectiveness, Phase A (data and settings)**
- Migration 057: `ce_scale` (4 or 5, default 5, CHECK) and `ce_labels` (JSONB, seeded with the existing labels) on `workspace_matrix_config`, and `source` on `risk_history` (`user`, `scale_switch`, `import`, `restore`, CHECK).
- `ce_fraction()` in `risk_status.py` is the single definition. `_score` uses the workspace scale.
- `CeConfigUpdate` validates labels: trimmed, 40 characters, unique on the effective label, no label equal to another level's number.
- `GET /api/v1/matrix-config/control-effectiveness/preview` and `PUT /api/v1/matrix-config/control-effectiveness`.
- Scale switch: config row `FOR UPDATE`, blocked while any risk is above the target scale (the dialog and error name up to 20 blocking risks), confirm required, set-based residual recalculation, one `risk_history` row per affected risk with `source = scale_switch`, one audit entry (module `Settings`) and one feed event (`ce_scale_change`).
- Risk create, update, import and restore read the config `FOR SHARE`. `update_risk` reads the config before applying field changes, which avoids a deadlock with a switch.
- `CE_SCALE_SWITCH_ENABLED` backend lock, exposed to the UI as `ce_scale_switch_enabled`.
- Control Effectiveness settings tab with the scale chips, level labels and a confirm dialog.
- Recycle restore rescores against the current matrix and scale, and restores every field. `_serialize` now keeps `linked_decision_at` and `source_submission_id`.

**Control effectiveness, Phase B (backend readers)**
- `HIGH_CONTROL_RATING` removed. Added `ce_avg_pct`, `is_high_control` and `ce_label`. `is_contradicted` takes the scale.
- Every `/5`, `*20` and `>= 4` replaced in the dashboard KPIs and evidence, the register stats, the executive dashboard, `report_facts` (the percentage map was removed and `_pulse_residual` takes the scale) and the AI insight prompt (it previously said "4%" for level 4).
- Migration 058: `snapshots_monthly.control_strength_pct`. The monthly delta reads it, falling back to the raw value on scale 5 for older rows.
- Daily snapshot entries now store `severity`, `ce_scale` and `ce_fraction`. `get_daily_deltas` rebases the baseline residual across a scale switch and adds `scaleChanged`.
- Report methodology and the PDF Engine line state the scale.

**Control effectiveness, Phase C (frontend)**
- The backend builds `ce_options`. RiskForm, RiskDetailModal and the UnifiedSection `/ 5` text and note use it.
- Import sends the raw cell text, and `resolve_ce_input` resolves a number or a label in the backend. This fixed labels being silently imported as Not assessed.
- Feed wording added for `ce_scale_change`, and `Settings` added to the audit module filter.
- The dead frontend `computeScore` was removed.
- `SMARTRISK_V2_SETUP.md` Risk Scoring Engine section updated.

**Other fixes**
- Unified trend card uses a calendar axis covering the last 6 months. Incident bars come from live incidents, and residual dots come from snapshots plus a live current month. Diagnosed on staging, which has no monthly snapshots because its jobs only run while the instance is awake.
- Triage reroute and close called the undefined `_get_sub_or_404`, causing a NameError. Both now use `_get_pending_sub`. The reroute toast shows the backend message.
- `.modal-hd` gradient replaced with a solid tint.
- A navy "Incident Configuration" divider was added before Incident Category in LookupEditor.
- Connectors: a plain-language partner explainer PDF was produced. No build decision has been made.

**Status:** Complete in code. The switch lock stays `False` until the staging tests pass.

**Carried over (do these first next session):**
1. Confirm migrations 057 and 058 are applied on production Supabase, staging Supabase and local (`alembic upgrade head`, with `alembic heads` showing `058`). One environment errored before the SQL was run.
2. Run the Phase C tests:
   - The form dropdown shows the labels.
   - The detail modal shows the label.
   - Import accepts "Weak", "4" and "Not assessed", and rejects "Bogus".
   - On staging only, set `CE_SCALE_SWITCH_ENABLED = True`, switch to 4, and check the counts, residuals, feed, audit and form.
   - Confirm a level-5 risk blocks the switch.
   Then decide whether to enable the switch in production.
3. Retest triage reroute and close, plus a double action returning 409. Verify the hardcoded `severity='Medium'` exists in each workspace's incident severity list.
4. Check whether Ruff `F821` is enabled and whether CI runs Ruff on `app/`.
5. Scheduler conflict: SETUP section 15 says Postgres job store, while staging behaves like an in-memory store on a sleeping instance. Read `app_main.py` and decide on a durable runner. This is needed before any scheduled connector.
6. Open decision: rebuild past residual points from `risk_history` (complete on the staging workspace checked), and whether to use logged dates as marked estimates. Check whether `_next_id` can reuse a deleted ID first.
7. Open decision: two remaining gradients in `index.css` (around lines 1984 and 4463).
8. Confirm `facts.py`, `narrative.py` and `build_report.py` (the standalone sample report tool, still on "of 5") are out of scope.
9. Connectors: await the partner discussion. The first build would be saved import mappings and a manual KRI model.
10. Re-upload every file listed below to the project, since the project copies are now stale.

**Files changed this session (36, plus 2 migrations):**

Backend: `alembic/versions/057_add_ce_scale_and_history_source.py` (new), `alembic/versions/058_add_control_strength_pct_to_snapshots_monthly.py` (new), `app/models/matrix_config.py`, `app/models/risk_history.py`, `app/models/snapshot.py`, `app/schemas/matrix_config.py`, `app/schemas/risk.py`, `app/services/matrix_config.py`, `app/services/risk_status.py`, `app/services/risk.py`, `app/services/recycle.py`, `app/services/snapshot.py`, `app/services/dashboard.py`, `app/services/report.py`, `app/services/report_facts.py`, `app/services/pdf_report.py`, `app/services/ai_risk.py`, `app/services/submission.py`, `app/api/v1/routes/matrix.py`

Frontend: `src/components/settings/ControlEffectivenessSettings.tsx` (new), `src/pages/Settings.tsx`, `src/pages/AuditLog.tsx`, `src/pages/TriageQueue.tsx`, `src/types/matrix.ts`, `src/types/report.ts`, `src/types/risk.ts`, `src/services/matrix.ts`, `src/hooks/useMatrix.ts`, `src/utils/scoring.ts`, `src/utils/feedEvents.ts`, `src/components/risks/RiskForm.tsx`, `src/components/risks/RiskDetailModal.tsx`, `src/components/risks/ImportModal.tsx`, `src/components/dashboard/UnifiedSection.tsx`, `src/components/settings/LookupEditor.tsx`, `src/index.css`

Docs: `SMARTRISK_V2_SETUP.md` (Risk Scoring Engine section), `SMARTRISK_V2_DECISIONS.md` (8 entries appended)

---

### Session 25: October 1, 2026, Dashboard Alignment, Triage Integrity, Export Rebuild, Filter Parity

**Completed:**

**Unified dashboard**
- Card titles darkened and bolded via `.im-label`. This also applies to the Risk and Incident dashboards and IncidentStatCards.
- Residual risk on Enterprise Risk Health rounded to a whole number.
- Category Overlap capped at one finding.
- Donuts enlarged (fluid width, 210px high), starting at 12 o'clock.
- Exposure and Incident Trend on a single Y axis, with the legend below the chart and the height raised to 230px via `.dash-chart-wrap.im-trend-chart`.
- Operational Feed "All" tab: already capped at 3 rows, so no change was needed.
- Health status explained: 73 is "Monitoring" by band (Healthy starts at 76), then capped to "At Risk" because one risk exceeds its category appetite. No change made.

**Tables**
- Audited every table class. Fixed zero edge padding on `.u-modal-table`, `.apt-guide-table`, `.sev-map-table`, `.sev-preview-table` and `.inc-driver-table` with a `table.<class>` block at the end of `index.css`.
- `.sev-preview-table` got tighter padding and a `.sev-preview-scroll` wrapper to stop it overflowing its card.

**Triage queue**
- Root cause of the "cleared" submission: Accept wrote `accepted` before the form opened. Cancel then stranded the record, out of the queue and with no actions available.
- Accept now only opens the promote form. Promote goes from `pending` to `accepted` in one transaction. The accept route, service, TS function and hook were removed.
- `_get_pending_sub` (row lock plus a 409 when not pending) now guards merge, reroute, close and promote.
- Stranded rows reset to `pending` via one-off SQL in Supabase. This was a data fix, so there is no migration.
- Browser drafts: autosave, Cancel keeps the draft, Discard clears it, Draft pill in the inbox, and stale drafts pruned. This also fixed promote fields leaking between submissions.
- Promote category is now a combo box (list plus free text) with a new-category hint. `ensure_category` returns the canonical spelling and keeps the default categories (this fixed a bug that wiped them).

**Risk register export**
- PDF option removed, so the export is CSV only.
- Column picker covering every field, remembered per workspace.
- Every cell escaped, plus a formula-injection guard, a UTF-8 BOM and CRLF line endings.
- Pages past 1,000 rows. "Current filters" reuses `riskParams`, and the Selected scope now works.
- Headers aligned to the import auto-map ("Date Logged", "Mitigation Status").

**Stat cards**
- `_apply_risk_filters` is shared by `list_risks` and `get_stats`, so all 8 filters now apply to both the table and the cards.
- The hardcoded `0.75` was replaced by `APPETITE_NEAR_RATIO`.

**Files changed this session (17, plus one data fix):**

Backend: `app/services/submission.py`, `app/api/v1/routes/submissions.py`, `app/services/lookup.py`, `app/services/risk.py`, `app/api/v1/routes/risks.py`

Frontend: `src/components/dashboard/UnifiedSection.tsx`, `src/index.css`, `src/components/settings/IncidentSeveritySettings.tsx`, `src/pages/TriageQueue.tsx`, `src/utils/triageDraft.ts` (new), `src/services/submissions.ts`, `src/hooks/useSubmissions.ts`, `src/components/risks/PrintModal.tsx`, `src/pages/RiskRegister.tsx`, `src/utils/riskExport.ts` (new), `src/services/risks.ts`

Docs: `SMARTRISK_V2_DECISIONS.md` (9 entries appended)

Data: one-off `UPDATE risk_submissions` resetting stranded accepted rows to pending (Supabase SQL editor, no migration)

**Status:** Complete in code. The browser checks below are carried over.

**Carried over (do these first next session):**
1. Confirm dashboard snippets 1, 2 and 4 are applied. The last screenshot still showed light titles and residual `3.5`.
2. Run the triage test checklist: draft survives navigation, Discard works, Promote clears the draft, and a double merge returns 409.
3. Run the export checks: all three scopes, a register over 1,000 rows if available, Excel opens ₦ correctly, and re-import of an exported file. Verify the importer parses ISO dates (`2026-09-17`). This is still unverified.
4. Filter the register by "Exceeds appetite" and confirm the Risk Volume card total equals the table row count.
5. Open decision: should the Healthy band start lower than 76, and should one appetite breach cap the status at At Risk or lower it by a single band?
6. Re-upload the stale project files: `SMARTRISK_V2_BUILD.md`, `src/services/risks.ts`, and the migrations after `028`.

**Next session starts with: Control Effectiveness Phase A**
1. Read SMARTRISK_V2_SETUP.md, SMARTRISK_V2_DECISIONS.md (the October 1 CE entry), then this file.
2. Alembic head is `056`, so the migration will be `057`. Re-run `alembic heads` to confirm before numbering.
3. Phase A scope: the migration (`ce_scale` and `ce_labels` on the matrix config table), the model, schema and service, `ce_fraction()`, `_score`, the scale-switch recalculation with the block and confirm rules, the Settings tab, and an update to the stale SETUP section (lines 983 to 987).
4. Edge cases to design for:
   - **Recycle bin:** Restoring a risk rated 5 into a 4-scale workspace must be validated.
   - **Concurrency:** Risk edits made during a scale switch. The switch runs in one transaction.
   - **Null versus 0:** Keep them distinct everywhere.
   - **Labels:** Blank labels fall back to the level number. Labels are trimmed, unique and length-capped, and keyed by level so a scale change adds or drops keys cleanly.
   - **Imports:** Unique labels prevent an imported label matching two levels.
   - **Frontend preview:** `utils/scoring.ts` must read the scale from config.
   - **Downstream text:** AI prompts and report methodology text that state the scale.
   - **Snapshots:** Trend comparisons across a scale switch.
   - **Appetite:** Appetite statuses shift when residuals are recalculated.
   - **Logging:** Decide whether the bulk recalculation writes risk_history and activity feed rows.
   - **Audit:** The scale change gets an audit log entry.
   - **Caches:** Invalidate the dashboard, risks and stats queries after a switch.
5. Phase B (backend `/5`, `*20` and `>= 4` replacements) and Phase C (frontend form, table, detail, import) follow. The scale selector stays locked at 5 until Phase B ships.

---

### Session 24: September 21, 2026 — PDF Report, AI Sector Guard, Preview Modal, Risk Table, Auth Parity

**Completed:**

**VerifyPin**
- Help text changed from "Contact your workspace Owner to remove it" to "Contact your workspace Admin for access"

**PDF Report**
- Top risks table restructured: columns now Risk ID, Risk Owner, Description, Level, Controls, Mitigations, Residual; Trend column dropped; font reduced to 7pt for data rows, 8pt header; Controls and Mitigations sourced from new fields added to RiskRow and compute_top_risks
- `mitigation_plan` added to RiskRow dataclass, `_fetch_risks`, `compute_top_risks`, and `compute_top_emerging_risks`
- `controls` added to `compute_top_risks` and `compute_top_emerging_risks` dicts
- `_level_badge_cell` now accepts `col_width` parameter (default 22mm); top risks table passes 18mm; font auto-reduces to 7pt when column under 20mm; prevents overflow
- Org name displayed beside logo on cover page using a 2-column inner Table; previously logo showed alone with no name label
- Header right side now reads from `title` variable instead of hardcoded "Risk Management Report"
- Report period added under title in header (7pt, right-aligned); period computation moved before `_make_doc` call so it can be passed as parameter; `_make_doc` receives new `period: str = ""` parameter
- STATUS, TREND, CONFIDENCE posture block removed from executive dashboard PDF block
- Recommendations: action title colour changed from TEAL to NAVY; numbered list bullet colour changed from TEAL to NAVY; "Done when" completion criterion colour changed from GREEN to NAVY; hardcoded `Helvetica-Bold` in numbered list changed to `f_bold()`

**AI Report**
- Sector injection guard added to `_guard_rules`: explicitly demotes industry/sector persona context to tone only; prevents AI from attributing sector-specific mechanisms to generic risk descriptions
- `{ind}` removed from system prompt persona in `top-risks`, `top-emerging-risks`, and `major-incidents` blocks only; `ai-exec-summary` and `executive-commentary` retain it (they reason about org holistically)
- Evidence anchor added to user prompts for all three data-specific blocks: "Base every claim only on each risk's/incident's own description field below"

**Methodology Block**
- `residual_model_matches_engine`, `supplied_model_is_subtractive`, and `pulse_residuals` in `services_report_facts.py` all lacked None guard on `control_effectiveness`; any workspace with an unassessed risk caused a TypeError that silently swallowed the block, leaving it blank in preview

**Report Preview**
- `NarrativeReviewModal` added as module-scope component; replaces inline textarea with a full-height modal showing AI text with a disclaimer banner and Save/Cancel buttons
- Disclaimer links to `/settings?tab=ai` in a new tab
- `AIExecSummary`, `ExecutiveCommentary`, and `ConclusionBlock` converted to use `NarrativeTA` (and therefore the modal)
- AI-not-run prompt added: before PDF download and before showing the email modal, checks if any AI-capable block is active and `aiData` is empty; shows confirmation if so
- `AI_BLOCKS` constant added to `src/types/report.ts`; imported in `ReportBuilder`
- STATUS, TREND, CONFIDENCE posture grid removed from `ExecutiveDashboardBlock` in preview; `postureColor` unused variable removed
- Highlights (executive dashboard) always editable regardless of whether AI has run; pre-fills with deterministic bullets when AI not run

**Risk Table**
- Risk ID: bold (`fontWeight: 700`), navy (#1F2854), no longer green
- Date logged, description, owner, business impact, financial exposure: muted colour (`var(--muted)`), no bold
- Severity and residual columns: bold retained (numeric values)
- Level badge and freshness pill: unchanged (class-controlled)

**Auth Pages**
- Login: `auth-left-note` ("2 weeks full access, no card required") removed; returning users do not need trial messaging
- Register: left panel replaced with identical steps structure from Login page; `STEPS` constant added; `auth-left-note` retained on register (appropriate for new signups); lucide imports `Clock`, `BarChart2`, `Activity` removed

**CSS**
- Added: `.rb-review-trigger`, `.rb-narrative-preview`, `.rb-review-btn`, `.rb-review-btn:hover`, `.rb-ai-disclaimer`, `.rb-disclaimer-link`, `.rb-disclaimer-link:hover`

**Status:** Complete. No incomplete items.

**Files changed this session (12):**

Backend: `app/services/pdf_report.py`, `app/services/report.py`, `app/services/ai_report.py`, `app/services/report_facts.py`

Frontend: `src/pages/VerifyPin.tsx`, `src/pages/Login.tsx`, `src/pages/Register.tsx`, `src/pages/ReportBuilder.tsx`, `src/components/reports/ReportPreview.tsx`, `src/components/risks/RiskTable.tsx`, `src/types/report.ts`, `src/index.css`

**Next session starts with:**

1. Read `SMARTRISK_V2_SETUP.md`, `SMARTRISK_V2_DECISIONS.md`, then this file.
2. Visual QA: generate a PDF with all blocks selected, inspect top risks table, header period, logo+name, recommendation colours, done-when colour.
3. Confirm methodology block loads in preview on a workspace with at least one risk where control effectiveness is not set.

---

### Session 23: September 17, 2026 — Risk Register, Report, AI, Dashboard, Auth Polish

**Completed:**

**Risk Register**
- Sort: added Risk.id ASC tiebreaker — eliminates row jumping on refetch
- Edit risk: clear filters on successful edit so updated risk stays visible; removed erroneous setPage(1) after user correction
- Appetite filter: server-side filter added to list endpoint via LEFT JOIN on appetite_thresholds; dropdown added next to risk level filter
- Replace Internal/External source badge with amber "Set Controls" badge when control_effectiveness is None or 0; clicking opens edit modal
- Freshness tooltip: rebuilt FreshTip component using existing CSS, position: fixed, colour-coded per state; added HoverTip variant for appetite and decision columns; all data-tip tooltips replaced; tooltip box sizing made responsive (auto width, max-width 175px, 10px fonts)
- Avg Residual stat card: whole number display, shows value/matrix_max using residual_max threaded through ControlSignal schema and type
- Top Owner stat card: value rounded to whole number

**Control Effectiveness**
- Distinguish None (not assessed) from 0 (assessed, zero effectiveness) throughout frontend and backend
- Dropdown labels renamed: None, 0-No effective control, 1-Weak, 2-Limited, 3-Moderate, 4-Strong, 5-Very strong
- RiskRow preserves None instead of collapsing to 0
- Fixed all None comparison crash sites in services_report.py, services_report_facts.py
- Avg control strength now includes 0, excludes None

**Report PDF**
- Cover page: title font reduced (26→20pt), proper vertical spacing between elements using Spacer rows
- Avg Residual shown as value/matrix_max in Risk Snapshot and Executive Dashboard KPI strips
- Top risks: band-count-aware filtering (5/4-band top 2, 3-band top 1); description truncation removed
- Rename "What Leadership Needs To Know" to "Highlights"
- Remove key risk movements block from frontend, types, PDF renderer, and compute registry
- Exposure index denominator now uses likelihood_scale × impact_scale; fixes 80% ceiling on non-5x5 matrices
- Set Controls amber badge added under risk ID in top risks PDF table
- Organisation name used instead of workspace name throughout report and AI
- Executive dashboard not rendering fixed (None comparison crash in compute_executive_dashboard)

**AI Report**
- Four-level posture classification added to report_facts: controlled, watch, elevated, breach
- posture key exported in build_fact_slice governance dict
- _guard_rules upgraded with posture-aware tone instructions per level
- Executive dashboard prompt calibrated to POSTURE guard; section retitled to Highlights

**Dashboard**
- Risk pressure card: Total Incidents replaced with Est Financial Exposure; respects currency setting via formatMoneyCompact
- Control Strength shows 0% with prominent 0 instead of dash
- Risk Health gauge shows % suffix at all values
- Avg residual score rounded to whole number in card and pressure modal
- KPISummary: est_financial_exposure field added to schema, service, and frontend type

**Auth / Login**
- Login page redesigned: numbered steps left panel, segmented tabs, mobile layout
- All auth submit buttons background changed to teal (#01b88e) with #00967a hover
- PIN page Unlock button text centred, button background teal
- External submissions: org name and logo pulled from workspace settings and displayed in page headers
- Logo removal bug fixed: undefined → null sent to backend; sidebar onError clears broken logo
- New public endpoint /external/brand/{tenant_id} for ExternalRisk and ExternalIncident branding

**External Submissions**
- TokenResolveResponse extended with org_name and logo_url
- ExternalSubmit Brandbar shows logo and org name
- ExternalRisk and ExternalIncident fetch brand on mount

**Misc**
- ReportPreview.tsx build error fixed (KeyRiskMovementsData removal)
- Risk table sort stable (created_at DESC, id ASC)
- services_report_facts.py _derive_posture method added
- Residual max helper _residual_max used consistently across all report and stats computations

**Status:** Complete

**Files touched this session:**

Backend new/modified:
- `app/services/risk.py` — sort tiebreaker, exposure fix, residual_max in ControlSignal, est_financial_exposure
- `app/services/report.py` — all report block compute changes, top risks, exec dashboard unit, org name
- `app/services/report_facts.py` — _derive_posture, posture in fact slice, None comparison fixes
- `app/services/pdf_report.py` — cover page, Set Controls badge, description truncation, avg residual unit, exec dashboard
- `app/services/ai_report.py` — posture guard, executive prompt calibration
- `app/services/dashboard.py` — est_financial_exposure computation
- `app/services/settings.py` — org name preference over workspace name
- `app/services/submission.py` — org_name and logo_url in token resolve
- `app/schemas/risk.py` — ControlSignal residual_max
- `app/schemas/dashboard.py` — KPISummary est_financial_exposure
- `app/schemas/submission.py` — TokenResolveResponse org_name, logo_url
- `app/models/risk.py` — no change (read only)
- `app/routes/risks.py` — appetite filter param
- `app/routes/reports.py` — org name pass-through
- `app/routes/external.py` — /external/brand/{tenant_id} endpoint
- `app/routes/submissions.py` — no change (read only)

Frontend new/modified:
- `src/pages/Login.tsx` — full redesign
- `src/pages/VerifyPin.tsx` — button centred, teal background
- `src/pages/ExternalSubmit.tsx` — brandbar org_name, logo_url
- `src/pages/ExternalRisk.tsx` — brand fetch and display
- `src/pages/ExternalIncident.tsx` — brand fetch and display
- `src/components/risks/RiskTable.tsx` — Set Controls badge, FreshTip, HoverTip, sort, filter clear on edit, appetite filter render
- `src/components/risks/RiskForm.tsx` — CTRL_EFF labels, None/null type, dropdown values
- `src/components/risks/StatCards.tsx` — residual_max display, whole number top owner
- `src/components/risks/EditRiskModal.tsx` — null init for control_effectiveness
- `src/components/dashboard/RiskSection.tsx` — Est Financial Exposure, control strength 0%, health %, currency
- `src/components/reports/ReportPreview.tsx` — KeyRiskMovementsData removal
- `src/components/reports/BlockSelector.tsx` — key-risk-movements removed
- `src/components/layout/Sidebar.tsx` — onError logo clear
- `src/components/settings/WorkspaceSettings.tsx` — logo removal null fix
- `src/store/settingsStore.ts` — no change (read only)
- `src/types/risk.ts` — control_effectiveness null, residual_max in ControlSignal, RiskCreate fix
- `src/types/report.ts` — KeyRiskMovementsData removed, BlockKey updated
- `src/types/dashboard.ts` — est_financial_exposure in KPISummary
- `src/utils/scoring.ts` — no change (read only)
- `src/index.css` — fresh-tip sizing, auth button teal, auth steps, auth seg, login redesign classes
 
---

### Session 21: September 8, 2026 — Admin Panel (Backend + Frontend)

**Completed:**

**Migrations (Supabase SQL run on both staging and prod databases):**
- Migration 046: `admin_accounts` table with self-referencing `created_by`, role, status, last_login
- Migration 047: `admin_audit_log` table with nullable `admin_id` (ON DELETE SET NULL), JSONB meta, two indexes
- Migration 048: `api_error_log` table with nullable `tenant_id`, JSONB request_body, three indexes
- Migration 049: `status TEXT NOT NULL DEFAULT 'ACTIVE'` column added to `tenants` table

**Backend new files:**
- `app/models/admin_account.py`: AdminAccount ORM model, self-referencing FK
- `app/models/admin_audit_log.py`: AdminAuditLog ORM model, JSONB meta
- `app/models/api_error_log.py`: ApiErrorLog ORM model, JSONB request_body
- `app/core/admin_security.py`: create_admin_token and decode_admin_token using ADMIN_JWT_SECRET, type claim enforced on decode
- `app/core/admin_deps.py`: get_current_admin and require_super_admin dependencies, get_db imported from app.core.dependencies
- `app/middleware/error_log.py`: ErrorLogMiddleware captures 4xx/5xx, fire-and-forget via asyncio.create_task, scrubs sensitive fields before storing body
- `app/schemas/admin.py`: full schema layer covering auth, admin accounts, workspaces, overview stats, user intelligence, error log, audit log
- `app/services/admin_auth.py`: login, write_audit_log shared helper
- `app/services/admin_panel.py`: get_overview_stats (2 queries, not 8), list_workspaces (one join query), update_workspace, list_platform_users, list_admin_accounts, create_admin_account, update_admin_account, list_errors, get_error_summary, list_admin_audit_log
- `app/api/v1/routes/admin_auth.py`: POST /api/admin/auth/login, GET /api/admin/auth/me
- `app/api/v1/routes/admin_overview.py`: GET /api/admin/overview/stats
- `app/api/v1/routes/admin_workspaces.py`: GET /api/admin/workspaces, PATCH /api/admin/workspaces/{tenant_id}
- `app/api/v1/routes/admin_accounts.py`: GET /api/admin/platform-users, GET/POST /api/admin/admin-accounts, PATCH /api/admin/admin-accounts/{id}
- `app/api/v1/routes/admin_errors.py`: GET /api/admin/errors, GET /api/admin/errors/summary, GET /api/admin/audit-log
- `seed_admin.py`: interactive multi-account seed script, queues all entries before DB write, duplicate check per email, minimum 12-char password

**Backend modified files:**
- `app/models/__init__.py`: AdminAccount, AdminAuditLog, ApiErrorLog registered
- `app/core/config.py`: ADMIN_JWT_SECRET (required), ADMIN_FRONTEND_URL, ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES (60) added, allowed_origins extended to include admin frontend
- `app/main.py`: ErrorLogMiddleware imported and registered before TenantMiddleware (innermost), five admin routers imported from app.api.v1.routes and mounted under /api prefix

**Admin frontend (new app at /admin/):**
- Scaffolded via `npm create vite . -- --template react-ts`, ESLint selected
- Additional packages: react-router-dom, @tanstack/react-query, zustand, axios, recharts
- `admin/src/index.css`: full admin CSS with light theme tokens (--bg #f6f8fa, --card #ffffff, --sidebar #1F2854 fixed), sidebar text pinned to rgba-white fixed values independent of theme tokens, drawer, search bar, select, detail row, toggle, auth split layout classes
- `admin/src/types/admin.ts`: all TypeScript types for admin panel
- `admin/src/services/api.ts`: adminApi axios instance, Bearer token interceptor, 401 auto-clear, unwrap helper, adminAuthApi, overviewApi, workspacesApi, usersApi, errorsApi, adminAccountsApi, auditApi
- `admin/src/store/adminAuthStore.ts`: Zustand store with persist middleware
- `admin/src/components/layout/Sidebar.tsx`: nav sections (Platform, Observability, Admin), active state via NavLink, sign out button
- `admin/src/components/layout/Shell.tsx`: token guard redirects to /login, Outlet renders pages
- `admin/src/pages/Login.tsx`: split panel layout matching Pulse auth pattern, navy left panel with brand and feature points, light right panel with form, show/hide password toggle
- `admin/src/pages/Overview.tsx`: platform stat cards, conversion and activation rate cards, hourly error bar chart (recharts), top error paths table, 60s auto-refresh
- `admin/src/pages/Workspaces.tsx`: searchable filterable table, status badges, edit drawer with all editable fields, derived status logic, mutation invalidates overview query
- `admin/src/pages/PlatformUsers.tsx`: platform accounts table, relative time display, ghost filter, ghost count in subtitle
- `admin/src/pages/ApiErrors.tsx`: error summary stats, hourly chart, filterable log table, detail drawer showing scrubbed request body, 30s auto-refresh
- `admin/src/pages/AdminAccounts.tsx`: admin account table, create/edit drawer, self-edit guards (cannot change own role or deactivate own account), "you" pill on current admin row
- `admin/src/pages/AuditLog.tsx`: audit entries newest first, before/after diff in detail drawer with strikethrough old and highlighted new values, action badge with readable English labels

**Status:** Complete

---

### Session 32: November 21, 2026, Workspace Brand Colors in Reports and the App

Built on staging 0827b2d. Delivered as 2 patches (`fixes/brand-colors-reports.patch`, then `fixes/brand-colors-app.patch`), then committed and pushed to staging by Claude at the user's request (246a4c2).

**Completed:**

**1. One brand palette (`backend/app/services/brand.py`, new)**
- `resolve_palette(workspace_settings)` is the only code that turns the stored `primary_color` and `accent_color` into colors. Missing or invalid values fall back to SmartRisk Teal and Navy.
- It returns the fills (`primary`, `accent`), the text on them (`on_primary`, `on_accent`: white, or ink when white does not read), text shades darkened to the same floors as `src/utils/brand.ts` (`primary_text` 2.5, `accent_text` 4.5), `accent_deep` (7:1, for large panels under light text), light tints and `series_2` (a second chart color kept apart from the accent).
- Default colors give exactly the old SmartRisk output.
- The settings response gains `brand`, the resolved palette.

**2. PDF and PPTX reports (`pdf_report.py`, `pptx_report.py`, `routes/reports.py`)**
- Export and email load the workspace palette and pass `palette=` to `build_pdf` and `build_pptx`.
- Both builders hold the palette in a `ContextVar` for one export, so parallel exports never share colors. The PDF named styles (`_S`) are re-colored per export.
- Covered: cover, header bars, table headers, titles, accent lines, KPI values, trend charts, commentary markers. Band, severity and RAG colors are unchanged. The report email header stays SmartRisk branded.

**3. App theming (`utils/brand.ts`, `index.css`, `types/settings.ts`, `ReportPreview.tsx`)**
- `applyBrandColors(brand)` takes the resolved palette and sets `--on-primary`, `--on-accent`, `--brand-accent-text`, `--brand-primary-text` and `--brand-accent-deep`. Old `{ p, a }` caches still load.
- New `:root` variables: `--on-primary`, `--on-accent`, `--accent-deep`, `--primary-text`. `--accent-text` uses the readable shade in light mode.
- 31 rules with white text on a brand fill now use `--on-primary` or `--on-accent`. 9 dark panels (AI card, brief, toast, tooltip, inactivity and offline banners, feedback header, Help start, incident insight card) use `--accent-deep`.
- Frameworks (`fw-`), Help (`hlp-`) and `.pl-tour-on` follow the workspace colors. The Report Builder preview uses the `BRAND_*` constants, and its bar fill moved to `style` because SVG attributes do not resolve CSS variables.

**Migrations:** none. Alembic head stays 066.

**Files changed this session:**

Backend: `app/services/brand.py` (new), `app/services/pdf_report.py`, `app/services/pptx_report.py`, `app/services/settings.py`, `app/schemas/settings.py`, `app/api/v1/routes/reports.py`, `tests/test_brand.py` (new)

Frontend: `src/utils/brand.ts`, `src/types/settings.ts`, `src/index.css`, `src/hooks/useSettings.ts`, `src/components/settings/WorkspaceSettings.tsx`, `src/components/reports/ReportPreview.tsx`

Docs: `docs/SMARTRISK_V2_BUILD.md`, `docs/SMARTRISK_V2_DECISIONS.md`, `docs/SMARTRISK_V2_SETUP.md`, `docs/session_archive.md`

**Checks (sandbox, fresh checkout of 0827b2d with both patches):** 169 pytest pass (11 new in `test_brand.py`, including all 25 blocks exported to PDF and PPTX with custom colors and no render errors), ruff shows no new findings, `npm ci`, `npm run lint` (0 errors) and `npm run build` pass. PDF and PPTX were rendered with a pale yellow brand and checked by eye.

**Incomplete (first tasks next session):**
1. Run the 5-step browser check in `fixes/brand-colors-app.md` (light brand, dark mode, Report Builder preview, back to defaults). The app was not checked in a browser in the sandbox.
2. On staging, export a PDF and a PPTX with a real logo and custom colors, and send one report email through Resend (not testable in the sandbox).

---
