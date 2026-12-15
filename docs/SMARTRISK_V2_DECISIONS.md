# SMARTRISK V2 DECISIONS LOG
 
Plain English record of every significant decision made during the build, who raised it, what the options were, and what was chosen and why.
 
---

## DECISION INDEX

One line per decision, newest first. Started November 16, 2026. Decisions before Session 29 are in the log below, by session.

- 2026-12-15: Setup status adds "Set up email briefings" (brief on with a recipient) and "Turn on follow-up" (an owner on the list has an email), 8 steps in all; Home button "Invite people" becomes "Invite Team" (partner's request).
- 2026-12-14: The loading screen stays at least 4.5 s on the first screen after sign-in or reload, so its animation plays once in full (partner's request); tagline says "risk posture".
- 2026-12-14: Help cards flip above their button when there is no room below and scroll if taller than the screen (CHECKS F23).
- 2026-12-14: Pages with no data on a new workspace show a guided empty state (what, why, first actions by permission, Help link), wording in utils/emptyGuides.ts (user's choice; CHECKS F22).
- 2026-12-14: One shared PageLoader (teal ring, "Loading page", the loading screen's slow and offline messages) is the loading state for every page; white spinners are not used on light pages (CHECKS F21).
- 2026-12-14: Router navigations do not use React transitions (useTransitions={false}), so a nav click shows the page spinner at once instead of holding the old page while code downloads (CHECKS F20).
- 2026-12-14: Only Home and sign-in stay in the main JS file (budget 200 KB gzipped, CHECKS F19); other pages and xlsx load on demand, and likely pages prefetch after the first screen unless Data Saver or 2G.
- 2026-12-14: Sign-out never waits for the server: POST /auth/logout is sent with keepalive, a "Signing you out" cover shows at once and the page still fully reloads; index.html shows a spinner until the app code runs (user report on 3G).
- 2026-12-14: The loading screen shows once per page load, after sign-in and the notice, and stays until the first page is ready (Home's data); no time cut-off, with slow (8 s) and offline messages. Never on the sign-in page (user's choice).
- 2026-12-13: Every signed-in account accepts a one-time Pulse use notice (version in settings.CURRENT_NOTICE_VERSION, text per version in src/utils/noticeText.ts), recorded per account on accounts (migration 086) and in the Audit Log as NOTICE_ACCEPTED / Account.
- 2026-12-13: New sign-ups accept the notice before setup Step 1; its Audit Log row is written to the first workspace the account creates (user's choice, option A).
- 2026-12-13: The app-start loading screen keeps the partner's navy radial fade and teal bar gradients, the second named gradient exception after the Home greeting (user's choice).
- 2026-12-13: The favicon is the SmartRisk box logo (frontend/public/favicon.svg), replacing the website favicon URL.
- 2026-12-12: Dashboard High Risks KPI and monthly snapshots count elevated risks on the same rated band as reports (user's choice); snapshots_monthly.high_risk_basis (migration 085) stops deltas comparing counts made on different rules.
- 2026-12-12: Report Builder rates a risk on its residual band when controls are applied (control effectiveness above 0), else on its inherent band, through one function, risk_status.rated_band (partner feedback).
- 2026-12-08: The bell dropdown is titled "Notifications" (was "Owner answers"), user's choice.
- 2026-12-08: "Owner Follow-up" reads "Follow-up" everywhere it shows, the Settings tab included (user's choice, replaces the 2026-12-02 choice to keep the tab name). Route and code names unchanged.
- 2026-12-08: Every email is built on services/email_layout.py. Workspace emails lead with the workspace logo (first letter when none) and name, SmartRisk only in the footer; password, trial, receipt and internal emails stay SmartRisk-branded (user's choice). The report email follows the workspace rule, replacing the 2026-11-21 note that it stays SmartRisk-branded.
- 2026-12-08: Public form submissions get an EXT-YYYY-NNNN reference (migration 084), one sequence per workspace through id_counters scope 'external', year in workspace time.
- 2026-12-08: A returned public submission gets a "Submit again" button that opens the same public form; public submissions are not edited in place.
- 2026-12-08: The report and brief emails show only figures present in their data, never sample values; email links use the app address (FRONTEND_URL), never a fixed domain.
- 2026-12-08: The owner reply page and the Workspace PIN page show the workspace logo from Settings.
- 2026-12-02: Every value typed by a person (public submitter, submission link, staff, workspace name) is HTML-escaped before it goes into an email body.
- 2026-12-02: Every AI system prompt is built by services/settings.ai_system: base rules, the workspace currency (never $ or a conversion), then the workspace policy.
- 2026-12-02: "Owner Follow-up" is shown as "Follow-ups" (sidebar, page, help); the route and the Settings tab name stay (user's choice).
- 2026-12-01: A settings manager can add an owner's email from an Awaiting owner item (user's choice: settings managers only). It saves to the owner list, clears a bounce for that address and a different email typed on the owner's affected risks, and queues all of that owner's unreachable items again.
- 2026-12-01: An owner answer waiting for review shows on the risk or incident side panel (answer, reason, suggested owner, Review link); a suggested owner on the owner list is picked in advance in the review window.
- 2026-12-01: The risk team learns of owner answers in the app, not by email: a bell in the top bar (new since each user last opened it), a count on Owner Follow-up and a Home line for answers waiting for review (user's choice).
- 2026-12-01: One answer per record and owner: a new high severity incident raises only the high severity request, and an answer closes the owner's other live requests for that record.
- 2026-12-01: When a workspace plan ends, owner links and reminders pause and pick up again after renewal (user's choice); queued requests are still not emailed.
- 2026-12-01: Resend bounces, complaints and suppressed addresses reach a signed webhook (POST /api/v1/webhooks/resend). The address is blocked per workspace until entered again on the owner list, and its requests move to Awaiting owner.
- 2026-12-01: The Resend webhook signature is checked by hand (Svix rules) instead of adding the svix package or upgrading resend.
- 2026-12-01: Owner requests are queued in owner_requests (migration 079) and emailed by a 2-minute scheduler job, so a rolled-back save never sends. One row per record, trigger and event; escalation and high severity also cool down for 7 days. Only a SHA-256 hash of the 14-day link token is stored.
- 2026-12-01: Bulk risk import never fires owner triggers. An owner who made the change gets no email (logged only). No owner, no email, or an ended plan is recorded as no_owner, unreachable or blocked_plan.
- 2026-12-01: Owner follow-up switches live in owner_loop_settings per workspace, in a new Settings tab, saved per switch (manage_settings).
- 2026-12-01: Owner answers that change the record's plan, status or owner (propose, already done, resolved, not mine) wait for risk team approval; simple answers apply at once.
- 2026-12-01: Owner response links are single use, expire after 14 days, answer 410 when unavailable, and record who answered as "<name> via owner link".
- 2026-12-01: Evidence from owners is a link (http or https), not a file upload.
- 2026-12-01: Changing a record's owner cancels the previous owner's queued email and open link.
- 2026-12-01: docs/SMARTRISK_V2_CHECKS.md is the build checklist; every bug adds a dated check.
- 2026-12-01: Owner emails other than High and Critical incidents go in one summary per owner at 8 AM workspace time on working days (user's choice).
- 2026-12-01: Owner reminder after 3 working days (1 for High and Critical incidents), then the Awaiting owner list after the same again; working days are Monday to Friday, no holidays in v1.
- 2026-12-01: A reminder carries a new link and the first link stays valid; both close once the owner answers.
- 2026-12-01: Only Feature 2 of Eddu's brief (owner response loop) is built, in 5 batches; Feature 1 (AI insight approval) is on hold.
- 2026-12-01: Owner emails live beside the owner names in lookups.risk_owner_emails (migration 078), backfilled from each owner's latest valid risk email. One resolver (services/lookup.resolve_owner_email) decides an owner's email: a valid email on the record wins, else the list's email.
- 2026-12-01: Owner loop v1 triggers: Escalate and appetite breach are one trigger, Control stale is dropped (no control records), Action due uses the risk's single target_date. Move Resend to Pro ($20/month) before go-live.
- 2026-12-01: Incidents get no owner_email column; an incident owner's email comes from the owner list by assigned_to.
- 2026-11-30: The user limit per workspace is 5 (was 25). Workspaces still on 25 move to 5; custom admin-set limits are kept (migration 077).
- 2026-11-30: When the user asks for a push, Claude updates the tracking files in the same push.
- 2026-11-30: The Pressure part "Open incident load" is renamed "Overdue incidents"; score cards show each part's contribution and detail from the backend, and the appetite cap changes only the status, never the score.
- 2026-11-27: Claude delivered the onboarding redesign as 7 patches; the user applies and pushes. A fix to a patch the user already applied ships as a new patch on top, never as an edited patch.
- 2026-11-27: Every new table's SQL turns RLS on and revokes anon and authenticated in the same migration (onboarding_drafts was fixed in 074).
- 2026-11-27: New workspaces start from SmartRisk suggested thresholds per sector (Eddu's November 2026 guide), shown as "SmartRisk suggested thresholds. Set in line with your board-approved risk appetite." Categories the user adds start at 13.
- 2026-11-27: Picking a sector pre-fills its suggested categories. The picks replace the 6 defaults; categories the user added are kept.
- 2026-11-27: The sector list is 10: Banking, Microfinance, Asset management, Other Financial Services, Oil & gas, Manufacturing, Technology, Government, Energy, Other. Finance moved to Other Financial Services; Healthcare removed; Insurance and Fintech fall under Other Financial Services.
- 2026-11-27: Join by email domain is off by default, switched on by an Admin for their own sign-in domain only, never for personal email domains, and every join needs Admin approval as Analyst or Manager.
- 2026-11-27: Profile photos live in the workspace-logos bucket under avatars/; the orphan sweep keeps files an account points at. Photos are never used in reports.
- 2026-11-27: The Risk Brief and Home greet by accounts.first_name.
- 2026-11-27: The top bar menu shows Settings only to members with manage_settings.
- 2026-11-27: Setup saves a server-side draft per account at each step (onboarding_drafts); the workspace is still created in one transaction at Finish. The 2026-08-23 atomic submit stands.
- 2026-11-27: Setup status is computed in the backend (home.build_setup) as one percent for the whole workspace; the matrix step is done once non-blank categories are saved; the label is "Setup status".
- 2026-11-27: accounts gains first_name and last_name (072); name is kept and written with them through one helper. Last name is required at sign-up.
- 2026-11-27: Appetite set, change and delete are written to the Audit Log.
- 2026-11-27: For the onboarding redesign: SrLogo stays, band 4 stays Critical, band colours come from the matrix config, mockup sample values are not used, and gradients in the partner's screens are allowed as designed.
- 2026-11-25: tenants.pin_attempts and pin_locked_until are dropped (migration 071). Setting or removing the PIN resets every member's PIN lock.
- 2026-11-24: The nightly recycle purge also clears api_error_log (30 days), rate_limit_counters (window over 2 days), expired revoked_refresh_tokens and scheduler_runs (7 days).
- 2026-11-24: render.yaml records the Render settings, with no preDeployCommand, because migrations stay hand-run SQL in Supabase.
- 2026-11-24: JWTs use PyJWT (python-jose removed). The unused supabase package is removed and PyJWT is pinned on its own.
- 2026-11-24: All AI features share one AsyncAnthropic client (services/ai_client.py) with a 30-second timeout and 2 retries.
- 2026-11-24: Refresh tokens carry a jti and are single use. Use and logout are recorded in revoked_refresh_tokens, a reuse after a 30-second grace ends every session of the account, and POST /auth/logout-all bumps token_version (migration 070).
- 2026-11-24: Saving workspace report settings needs print_reports, the same as export, email and templates.
- 2026-11-24: Request fields have size limits (schemas/limits.py), and bodies over 5 MB (12 MB for uploads) are refused with 413.
- 2026-11-24: Production refuses to start with a JWT secret under 32 characters, the example value, or an admin secret equal to the user secret. Other environments log a critical warning.
- 2026-11-24: bcrypt is pinned to 5.0.0, and input is cut to 72 bytes in one helper so long passwords never error and old hashes still match.
- 2026-11-24: Risk, incident and submission numbers come from one id_counters row per workspace and scope, taken with an atomic upsert seeded from the highest number in use. Formats are unchanged, and a deleted record's number is not reused (migration 069).
- 2026-11-24: Submission references are unique per workspace. The index is skipped with a notice where old duplicates exist, so no emailed reference is renamed (migration 069).
- 2026-11-24: external_submissions gets an index on (tenant_id, status) for the pending list (migration 069).
- 2026-11-24: A plain ValueError is no longer sent to users; it is logged and answered with the generic 500. User-facing errors raise ValidationError, which now subclasses ValueError. This replaces the 2026-09-10 ValueError to 422 mapping.
- 2026-11-24: Missing AI or email configuration raises ServerError with a plain message, not the variable name.
- 2026-11-24: Every error reply uses the envelope: HTTPException, request validation (readable "field: problem" text, raw input left out), rate limit (429) and IntegrityError (409).
- 2026-11-24: Logging is set up once at startup (time, level, logger, request id), and X-Request-ID is returned on every reply. Sentry is not added.
- 2026-11-24: The error log blanks any field whose name contains token, password, pin, secret, key, otp, credential or authorization, at any depth, and records crashes with the error type and first line.
- 2026-11-24: Request emails are sent from a worker thread (services/offload.py run_in_background); scheduled emails and the report and brief sends are awaited with asyncio.to_thread.
- 2026-11-24: bcrypt hashing and checks, and PDF and PPTX building, run in worker threads with asyncio.to_thread. No job queue is added.
- 2026-11-24: An SLA breach alert is sent once per incident, recorded in incidents.escalated_at; a failed send retries next hour (migration 068).
- 2026-11-24: Each scheduled job slot is claimed in scheduler_runs (job id + nearest minute) so it runs once across app copies; advisory locks were not used because of the transaction pooler (migration 068).
- 2026-11-24: Claude pushes each gap map batch to staging directly, with a .md notes file, at the user's request.
- 2026-11-24: PIN lockout counts per member (workspace_members.pin_attempts, pin_locked_until), replacing the per-workspace lock in setup section 28 (migration 067).
- 2026-11-24: Failed PIN and admin sign-in attempts are written in their own committed session (services/lockout.py), so the request rollback cannot undo them.
- 2026-11-24: Admin sign-in is limited to 5 per minute per IP and locks the admin for 15 minutes after 5 wrong passwords (migration 067).
- 2026-11-24: Approving or returning an outside submission needs manage_risks (risk) or manage_incidents (incident); the pending list and count show only types the member can review.
- 2026-11-24: Reviewer and actor columns store the email. Old account ids are backfilled only where the account is a member of that workspace, with a backup table for the downgrade.
- 2026-11-24: The public form reads the caller IP through client_ip (trusted proxies only) and is limited by slowapi on top of the DB counters.
- 2026-11-24: Sign-in with an unknown email still runs one bcrypt check, so reply time does not reveal which emails exist.
- 2026-11-21: Claude committed and pushed Session 32 to staging at the user's request.
- 2026-11-21: Light brand colors are made readable by derived text colors, not blocked on save.
- 2026-11-21: The report email header stays SmartRisk branded.
- 2026-11-21: Reports always use the workspace colors, with no on/off switch.
- 2026-11-21: Workspace brand colors come from one backend palette (services/brand.py) used by the app, PDF and PPTX.
- 2026-11-17: Public form headers show no fixed subtitle; the department link shows its department.
- 2026-11-17: The public incident form shows the workspace's own severity levels and rejects others.
- 2026-11-17: Public incident cost confidence keeps the 3 stored values; the incident date and time are stored as entered, marked UTC.
- 2026-11-17: On the department link, "already happened" shows a button to the incident form. The forms are not merged.
- 2026-11-17: Past-only dates (date logged, last tested, incident dates) cannot be in the future, checked in the backend against UTC+14.
- 2026-11-17: The Home greeting, sky and date follow the workspace time zone, computed in the backend (morning from midnight).
- 2026-11-16: A control is evidenced only with a recent independent test and an evidence document on file.
- 2026-11-16: Evidence documents: one per risk, private bucket, backend upload, 60-second signed links, preview for every risk-module member.
- 2026-11-16: Incident owner is picked from Taxonomy only, and owner removal is blocked while risks or incidents use it.
- 2026-11-16: Open lists are drawn by the app (PickList) so they use the app font.
- 2026-11-16: Analytics tables page at 10 rows.
- 2026-11-16: Changes are delivered as patches only. Claude does not commit or push.
- 2026-11-16: Ask Pulse keeps action words (add, new, change, edit, update, set) as search terms.
- 2026-11-16: On 5-band matrices the top two bands (Critical, Extreme) escalate in AI status.
- 2026-11-16: AI insight status follows the workspace matrix by band position, never band names.
- 2026-11-16: HELP_REPORT_EMAIL defaults to info@smartrisksheets.com in every environment, blanked in tests.
- 2026-11-16: The email address is not shown in the profile menus.
- 2026-11-15: The Home greeting names the organisation in bold, falling back to the workspace name.
- 2026-11-15: PRO is a display label for the PAID plan, with no migration.
- 2026-11-14: Report export, email and template writes need print_reports.
- 2026-11-14: One saved report draft per user per workspace (migration 065).
- 2026-11-14: Report Builder built as the full pack.
- 2026-11-14: Incidents keep 3 impact confidence values, and suggested risks are category based.
- 2026-11-14: Recycle bin restore and purge need manage_risks or manage_incidents.
- 2026-11-13: Residual and appetite are shown as whole numbers, rounded in the backend.
- 2026-11-13: Risks get a title column (migration 063).
- 2026-11-13: Control outcome is one merged list with Held and Not known.
- 2026-11-13: One incident status line, New to Closed (migration 064).
- 2026-11-13: Treatment words keep their stored values.
- 2026-11-13: Home takes /, the dashboard moves to /analytics.
- 2026-11-13: The Home greeting sky fade is the only allowed gradient.
- 2026-11-13: Pulse UI tokens go into index.css, not a separate stylesheet.

---
 
## Session 1 and 2: Scaffold and Migrations
 
**Decision: Defer Supabase schema sync to deployment**
Raised by: Builder recommendation
Options: Sync Supabase immediately after each migration, or defer to deployment
Chosen: Defer to Phase 16
Why: Running SQL against Supabase during active development means every schema change requires two steps. If the schema evolves (which it will), Supabase needs patching manually each time. Alembic migration files are the source of truth. At deployment, `alembic upgrade head` pointed at Supabase applies everything in one shot.
 
**Decision: asyncpg requires one statement per op.execute()**
Raised by: Runtime error on migration 015
Why it matters: asyncpg treats every `op.execute()` call as a prepared statement and rejects multiple DDL statements in one string. Every future migration must use one `op.execute()` per statement. Discovered by batching all 19 indexes in one call and hitting a ProgrammingError.
 
**Decision: Composite primary key on risks and incidents**
Chosen: `PRIMARY KEY (id, tenant_id)`
Why: Risk IDs like R-001 are tenant-scoped, not globally unique. Two tenants can both have R-001. The composite key enforces this at the database level and makes every query naturally scoped to a tenant.
 
**Decision: token_version on accounts for refresh token revocation**
Raised by: Security gap identified during auth build
Options: No server-side revocation, Redis blacklist, token_version column
Chosen: token_version integer on accounts
Why: Redis adds infrastructure complexity. Token version is a single integer column, zero extra dependencies. On deactivation or password change, increment the version. All outstanding refresh tokens with the old version are rejected on next use. Access tokens have 15-minute TTL so worst-case exposure after revocation is 15 minutes, which is the accepted industry tradeoff.
 
**Decision: PIN lockout tracked in database**
Raised by: Security gap identified during auth build
Options: IP-based rate limit only, attempt counter in memory, attempt counter in database
Chosen: pin_attempts and pin_locked_until columns on tenants table
Why: IP-based limiting is bypassable via proxies. Memory is lost on restart. Database is persistent and works across multiple server instances. 5 attempts triggers a 15-minute lockout. Attempts reset to 0 on successful PIN entry.
 
**Decision: type claim on JWT to prevent refresh token used as access token**
Raised by: Security gap identified during auth build
Chosen: Stamp `type: "access"` on all access tokens, `type: "refresh"` on refresh tokens. `get_current_account` rejects any token where type is not "access".
Why: Without this, a stolen refresh token could be submitted as a Bearer token and pass auth. One extra field in the JWT payload closes the attack surface completely.
 
**Decision: Last owner protection in deactivate_member**
Raised by: Security gap identified during auth build
Chosen: Check owner count before deactivating. If the member being deactivated is the last Owner, reject with PermissionDeniedError.
Why: A workspace with no Owner has no recovery path. No one can invite users, change settings, or manage billing. The check is a single COUNT query and adds negligible overhead.
 
**Decision: Read workspace ownership limit from database, not JWT**
Raised by: Security gap identified during auth build
Options: Read plan from JWT claims, read plan from database
Chosen: Query the tenants table for owned workspaces with plan=PAID
Why: The JWT is issued at login and may be stale. If a plan was upgraded or downgraded since the token was issued, the JWT carries the old value. The database is always current.
 
**Decision: Lazy-load Supabase client**
Raised by: Server startup error when SUPABASE_URL is empty
Options: Module-level instantiation, lazy-load via _get_supabase()
Chosen: Lazy-load via _get_supabase() function
Why: Module-level instantiation runs when Python imports the file. If SUPABASE_URL is missing or invalid, the entire server fails to start. Lazy-loading defers validation until the first actual auth call, so the server starts cleanly in any environment.
 
**Decision: Frontend design system ported from GAS Styles.html**
Raised by: Discovered after writing index.css from scratch
Options: Write new design system, port existing GAS design system
Chosen: Port existing GAS design system faithfully
Why: The product already has an established visual identity. Users migrating from v1 expect visual continuity. The GAS Styles.html contains 3,484 lines of refined, production-tested CSS. Recreating it from scratch risks inconsistency and wastes work that was already done.
 
Key design decisions extracted from the port:
- Sidebar is LIGHT (#f8fafc), not dark navy
- App layout is CSS Grid (260px 1fr), not flexbox
- Sidebar collapses to 68px, not hidden
- Topbar uses glassmorphism: rgba(246,248,250,.85) with backdrop-filter blur
- Border radius is 14px-18px throughout, not 8px
- Font weight is 700-900 throughout, not 400-600
- Table headers are navy #1F2854 with white text
- Dark mode uses [data-theme="dark"] attribute, not .dark class
- Auth page: left panel is 55% navy, right panel is 45% warm cream #F5F4EF
**Decision: Inline styles permitted for simple one-off cases**
Raised by: Back-and-forth creating CSS classes for single-use values
Chosen: Inline styles are permitted when creating a CSS class would add more complexity than the style itself. Examples: `style={{ color: '#01b88e' }}` on a single accent span, `style={{ maxWidth: 480 }}` on a narrow wrapper, simple flex layouts on one-off containers.
Not permitted: layout-critical styles, dark mode affected styles, anything that repeats across multiple components.
 
**Decision: Register flow uses Supabase Auth email/password**
Raised by: GAS used Google OAuth, v2 needs its own registration
Chosen: Standard email + password registration via Supabase Auth sign_up, backend creates accounts row, returns base token scoped to no workspace, frontend redirects to /workspaces/create.
Why: Supabase Auth handles password hashing, email verification, and session management. The backend only needs to create the accounts row and issue a JWT.
 
**Decision: Password reset uses Supabase JS client on frontend**
Raised by: Reset token arrives in browser URL hash from Supabase email link
Options: Supabase hosted UI, custom page without Supabase JS, custom page with Supabase JS
Chosen: Custom branded page on Vercel domain using Supabase JS client
Why: The reset token always arrives in the browser URL hash via Supabase's email link. Only the Supabase JS client can parse that hash and exchange it for a session. The hosted UI is unbranded. Vite tree-shaking keeps the bundle impact minimal. supabase.ts is isolated to one file and only imported by ForgotPassword.tsx and ResetPassword.tsx.
 
**Decision: Frontend validation is incomplete at Phase 3 close**
Status: Known gap, tracked
What is missing: Real-time inline validation on blur, .invalid class applied per field, field-level error messages below each input, password strength indicator on Register and ResetPassword, name minimum 2 characters.
What is present: HTML5 type="email" and required, submit-time password length and match checks on Register and ResetPassword.
Next session opens with completing this before Phase 4.
 
**Decision: Supabase dashboard redirect URL config**
Required before reset password works in any environment:
- Site URL: Vercel production domain
- Allowed redirect URLs: https://your-domain.vercel.app/reset-password and http://localhost:5173/reset-password

**Decision: Delta polarity rules are product standard (July 30, 2026)**
Source: GAS delta signal audit session
Locked rules:
- avgResidual: UP IS BAD (red arrow up, green arrow down)
- highRiskCount: UP IS BAD
- totalRisks: UP IS BAD
- controlEff: UP IS GOOD (green arrow up, red arrow down)
- openIncidents: UP IS BAD
- avgMttr: UP IS BAD
All v2 frontend components rendering a delta must reference this list.
Arrow follows sign of delta. Color follows polarity of the metric.
These are two independent signals and must never be conflated.

**Decision: Dashboard endpoint returns healthDelta as a dedicated field (July 30, 2026)**
Source: GAS health card inversion bug
Chosen: Backend computes and returns healthDelta explicitly. Health = 100 minus exposure.
healthDelta = -(avgResidual delta). Do not return avgResidual delta and ask the frontend to invert.
Why: Inversion on the frontend was the root cause of the GAS bug. Backend computation is explicit
and testable.

**Decision: monthKey is always yyyy-MM plain string, never a date type (July 30, 2026)**
Source: GAS period label bug
Chosen: Write and return monthKey as VARCHAR always. snapshots_monthly.monthKey is already VARCHAR.
No migration needed. Never store as date type. Never cast to date on read.

**Decision: Snapshot delta is included inside the main dashboard API response (July 30, 2026)**
Source: GAS race condition between parallel calls
Chosen: Single dashboard response contains both current KPIs and snapshot delta.
Fallback logic: if the most recent stored snapshot is already the current month, use the row
before it as the baseline. This ensures delta is meaningful for the whole month after snapshot day.

**Decision: Risk register sorted by id.asc() not created_at.desc() (July 31, 2026)**
Raised by: Edited risks jumping position after bulk import
Chosen: ORDER BY Risk.id ASC as the sole sort. No secondary sort needed since IDs are unique per tenant.
Why: Bulk-imported risks share nearly identical created_at timestamps (milliseconds apart in the same transaction). Sorting by created_at on a tied group is non-deterministic and produces different row order on each query. Risk IDs are zero-padded three digits (R-001, R-033) so string sort is numerically correct up to R-999. ID sort is completely stable because no operation ever changes a risk's ID.

**Decision: db.refresh(risk) required after db.flush() before model_validate (July 31, 2026)**
Raised by: MissingGreenlet ValidationError on updated_at after create and update
Chosen: await db.refresh(risk) immediately after await db.flush(), before any model_validate call on the ORM object.
Why: db.flush() writes the row but marks server-generated columns (updated_at, created_at set by server_default=func.now()) as expired in the SQLAlchemy identity map. Pydantic's from_attributes=True then tries to lazy-load the expired attribute, which requires a synchronous greenlet that does not exist in async context. db.refresh() issues a SELECT to reload all columns eagerly before Pydantic reads them. This pattern is required in every service write function that returns a model_validate result.

**Decision: Users route builds response dict directly, no model_validate on WorkspaceMember ORM (July 31, 2026)**
Raised by: 500 on GET /api/v1/users, WorkspaceMemberResponse.model_validate(m) failing
Chosen: Build response dict directly from both m (WorkspaceMember ORM) and a (Account ORM) without calling model_validate.
Why: WorkspaceMember does not carry email or name columns. Those live on Account. model_validate on an incomplete ORM object fails before any dict merge can correct it. Direct construction from both objects is simpler, eliminates the validation step, and produces the identical response shape.

**Decision: Freshness tooltip uses position:fixed with getBoundingClientRect (July 31, 2026)**
Raised by: Tooltip clipped by table-wrap overflow:auto, flickering caused by cursor movement between badge and tooltip
Chosen: position:fixed, coordinates captured once on mouseenter via getBoundingClientRect, no recalculation during hover.
Why: position:absolute cannot escape an overflow:auto ancestor regardless of z-index. Fixed positioning renders in viewport coordinate space, fully outside the scroll container. Storing coordinates once on enter eliminates the feedback loop where moving toward the tooltip triggers mouseleave on the badge, hiding the tooltip, then mouseenter again, causing the flicker.

**Decision: Category select uses static GAS default list, owner select fetches /api/v1/users (July 31, 2026)**
Raised by: AddRisk and EditRisk modals had free text inputs for category and owner
Chosen: Static CATEGORIES list sourced from LookupService.gs LOOKUP_DEFAULTS.Category. Owner select populated by useEffect fetch on mount. Both selects include escape-hatch options for values not in the list.
Why: Phase 8 will replace static categories with a dynamic lookups endpoint. Static list covers the six standard GAS categories. Owner fetch uses the already-built users endpoint. Escape-hatch options handle imported or legacy data that does not match the static list.

**Decision: RiskTable loading state only shown on initial load, not background refreshes (July 31, 2026)**
Raised by: Edited risks appearing to jump position because table blanked out and repainted
Chosen: Full loading replacement only renders when loading is true AND risks.length is zero.
Why: On background refreshes after create, edit, or delete, risks holds the previous page's data. Replacing the entire table with a loading screen causes a visible blank-and-repaint that makes rows appear to jump. Keeping the stale data visible during refresh gives a stable experience. The new data replaces it smoothly when the fetch resolves.

**Decision: Report Builder implements all 20 blocks, not 16 (August 4, 2026)**
Source: Phase 7 build session
Raised by: Build doc said 16 blocks. GAS Reportservice.gs REPORT_BLOCK_REGISTRY has 20.
Chosen: Implement all 20 blocks. GAS source is authoritative over the build doc.
The 4 additional blocks are: risk-ownership, incident-analytics, executive-dashboard, key-risk-movements.
key-risk-movements returns has_data: false in v2 because risk_history only stores residual_score, not level changes. A dedicated level-change history table is needed before this block can fully compute. This is tracked as a future phase item.

**Decision: strftime platform rule locked (August 4, 2026)**
Source: Windows runtime ValueError on %-d format code
Rule: Never use strftime("%-d") (Linux) or strftime("%#d") (Windows) in any backend service.
Use .day (the integer attribute on date and datetime objects) for zero-stripped day output. This is cross-platform and produces the same result on all operating systems.

**Decision: apiPost and apiGet unwrap the response envelope (August 4, 2026)**
Source: Frontend "Cannot read properties of undefined (reading 'block_data')" runtime error
Behavior: Both functions return res.data.data, which is the inner payload of the API envelope.
Rule: Never add .data on the result of apiPost or apiGet. Type the generic parameter as the inner payload shape only, not the full envelope. All existing and future service functions must follow this pattern.

**Decision: Non-component exports must not live in React component files (August 4, 2026)**
Source: Fast Refresh warning on BLOCK_LABELS export from ReportPreview.tsx
Rule: Constants, maps, and configuration objects are moved to src/types/ or src/utils/. A file that exports both a React component and a non-component value breaks Fast Refresh and causes confusing hot-reload behavior. BLOCK_LABELS moved to src/types/report.ts as the canonical location.

**Decision: SQLAlchemy column type casting is required at ORM read time (August 4, 2026)**
Source: Pylance errors across services/report.py fetch functions
Rule: All string column reads are wrapped in str(). All Numeric, Date, DateTime columns passed to helper functions typed as object receive # type: ignore[arg-type] on that specific line only. Boolean column literal assignments receive # type: ignore[assignment]. Column comparisons use str() on both sides. JSONB columns returned as dict use dict() wrap. These are project-wide conventions applied at every ORM read point.

---

## Session 9: August 6, 2026 — Phase 8 Settings, Lookups, Frameworks, Help

**Decision: All workspace settings stored in workspace_settings JSONB column on tenants table (August 6, 2026)**
Raised by: Phase 8 design review
Options: Add 40+ individual columns to tenants table, use a separate settings table, use JSONB blob on tenants
Chosen: JSONB blob on tenants.workspace_settings for all settings except name, industry, currency_symbol, logo_url
Why: 40+ individual columns would require a large migration and make the schema brittle for future settings additions. A separate table adds a join on every settings read. JSONB on tenants is one read with no join. Name, industry, currency_symbol, and logo_url remain as top-level columns because they are used in joins, filtering, and display contexts elsewhere. All other settings (theme, roles, permissions, AI, alerts, brief) are merged into the JSONB blob via dict merge on write.

**Decision: SettingsData is the canonical type name for workspace settings (August 6, 2026)**
Raised by: TypeScript error ts(2300) duplicate identifier in pages/Settings.tsx
Options: Rename the interface, rename the component, use import aliasing
Chosen: Rename the interface from WorkspaceSettings to SettingsData in src/types/settings.ts. Update all import references across services/settings.ts, hooks/useSettings.ts, components/settings/WorkspaceSettings.tsx, pages/Settings.tsx.
Why: WorkspaceSettings is already bound as the React component name in Settings.tsx. TypeScript does not allow two bindings with the same identifier in the same module scope, regardless of whether one is a type import. Renaming the interface is cleaner than aliasing the import at every call site. SettingsData accurately describes the shape: it is the data returned by the settings API, not a UI concept.

**Decision: Logo upload goes directly from browser to Supabase Storage, backend stores URL only (August 6, 2026)**
Raised by: Phase 8 logo upload design
Options: Upload binary through FastAPI, upload directly from browser to Supabase, store as base64 in JSONB
Chosen: Frontend uploads file directly to Supabase Storage workspace-logos bucket using the Supabase JS client, gets back a public URL, then passes that URL to PATCH /api/v1/settings
Why: Routing binary files through FastAPI adds request size limits, multipart parsing complexity, and memory pressure on the server. Base64 in JSONB balloons the tenant row and is unreadable from external tools. Direct Supabase Storage upload is already supported by the existing supabase-js client, adds zero new infrastructure, and keeps FastAPI stateless. Bucket name is workspace-logos, bucket is public, two policies required (INSERT authenticated, SELECT anon and authenticated).

**Decision: Supabase Storage is preferred over Cloudinary for logo storage (August 6, 2026)**
Raised by: Question during Phase 8 build
Chosen: Supabase Storage
Why: Supabase Storage is already in the stack. No new account, no new API keys, no new SDK, no new failure point. The workspace logo use case is upload once, display once. There are no transformation requirements (no auto-crop, no responsive srcsets, no WebP conversion at scale) that would justify Cloudinary. The Supabase free tier (1 GB storage, 2 GB egress) will never be pressured by B2B workspace logos. Cloudinary is the right choice for consumer-facing apps with heavy image transformation needs.

**Decision: PINSettings folded into WorkspaceSettings component, not a separate file (August 6, 2026)**
Raised by: Build checklist listed PINSettings.tsx as a separate component
Chosen: PIN set and remove live as a section inside WorkspaceSettings.tsx, not a separate file
Why: PIN management has no state independent of the Workspace tab. It shares the same save context and is shown in the same tab in the GAS reference. A separate file would require passing the same props and mutation references down with no additional encapsulation benefit. The Workspace tab is the natural home for PIN since it controls who can enter the workspace.

**Decision: Settings tab visibility uses CSS class toggling, not conditional rendering (August 6, 2026)**
Raised by: Tab switching causing form state loss
Options: Unmount inactive tabs (conditional render), keep all tabs mounted with CSS visibility control
Chosen: All tab panels remain mounted, active class toggled via tab-panel and tab-panel.active CSS classes
Why: Conditional rendering unmounts the inactive tab's React tree, which destroys all local useState values. A user who partially fills the Alerts form, clicks to the Workspace tab, then returns would lose all unsaved Alerts inputs. CSS-driven visibility keeps all components mounted and all form state intact throughout the session. This matches the GAS behavior where all tab sections are always in the DOM.

**Decision: setState-in-useEffect replaced with outer gate and inner content component pattern (August 6, 2026)**
Raised by: React lint error "Calling setState synchronously within an effect can trigger cascading renders" in LookupEditor.tsx and NotificationPrefs.tsx
Root cause: Both components used useEffect to initialize form state from async data. React flags setState inside an effect body as it causes an extra render cycle on every data load.
Chosen: Split each component into an outer gate (handles loading and null data) and an inner content component (receives data as guaranteed non-null prop, initializes useState with lazy initializer). No useEffect needed.
Why: The lazy useState initializer (() => derived value) runs exactly once at mount. Since the outer gate only mounts the inner component when data is available, the inner component's useState initial values are always correct on first render. This pattern eliminates both the lint warning and the extra render cycle. Applied to LookupEditor and NotificationPrefs.

**Decision: ValidationError added to core/exceptions.py with HTTP 422 (August 6, 2026)**
Raised by: services/settings.py rejecting empty workspace name required a named exception
Chosen: Add ValidationError to core/exceptions.py. Map to 422 Unprocessable Entity in main.py exception map.
Why: 422 is the correct status for input that passes schema validation (SettingsUpdate accepts any string for name) but fails business logic (empty string is not a valid workspace name). Using 400 would conflict with FastAPI's own 400 for malformed request bodies. Adding ValidationError keeps the exception vocabulary consistent with the existing pattern in core/exceptions.py.

**Decision: Frontend settings service API paths must include /api/v1/ prefix (August 6, 2026)**
Raised by: GET /settings returning 404, confirmed via server logs showing request hitting /settings instead of /api/v1/settings
Root cause: services/settings.ts was written with short paths (/settings, /notifications/prefs). The axios base URL is http://localhost:8000 only. Unlike other service files (services/risks.ts, services/incidents.ts) which all use the full path, settings was inconsistently written.
Chosen: All six functions in services/settings.ts corrected to use full /api/v1/ paths.
Rule reinforced: Every service file in this project must include the full /api/v1/ path. The axios baseURL never includes the prefix. This is a project-wide convention established in Phase 4 and must be followed in every new service file.

**Decision: Frameworks and Help pages completed in Phase 8 session (August 6, 2026)**
Raised by: User request at session start
Status: Both pages fully complete. They are static informational pages with no API calls. fw-* CSS classes added to index.css for Frameworks, hlp-* classes for Help. Both class sets translated from GAS hardcoded color variables to index.css CSS variables for dark mode compatibility. These pages close two items from the Phase 13 scope (all page routes registered in App.tsx).

**Decision: All external submissions routed through pending queue, including incidents (August 6, 2026)**
Raised by: GAS reference read. External_Add_Incident.html submits directly to action=createIncident, bypassing the pending review step that exists for risks.
Options: Match GAS behavior (direct write to incidents table), or add a pending queue for both types.
Chosen: All external submissions, risk and incident, go through the external_submissions table with status PENDING. An authenticated analyst must approve before any record is written to the risks or incidents table.
Why: The GAS direct-write behavior was a design gap, not an intentional product decision. Allowing unauthenticated users to write directly to the incident register creates a data quality and security risk. Consistency matters: a team reviewing a risk submission queue would also expect to see incident submissions in the same queue. The pending table already existed for risk submissions. Extending it to incidents adds no schema or migration work, and the approval flow is identical.

**Decision: External submission emails are non-blocking (August 6, 2026)**
Raised by: Email delivery failure would otherwise cause the entire submission request to fail with 500, which is unacceptable for a public-facing form.
Chosen: All three email functions (send_submission_confirmation, send_approval_email, send_return_email) are called inside try/except blocks. Failures are logged as warnings. The submission or review action succeeds regardless of email outcome.
Why: Email delivery is a best-effort notification, not a transactional guarantee. A submitter not receiving a confirmation email is a minor inconvenience. A submitter receiving a 500 error on their submission, or an analyst receiving a 500 when approving, is a product failure. Resend is reliable but external; wrapping all outbound calls in non-blocking try/except is the correct pattern for any external IO in a critical path.

**Decision: Public form pages use plain fetch(), not apiPost() from services/api.ts (August 6, 2026)**
Raised by: ExternalRisk.tsx and ExternalIncident.tsx are served to unauthenticated users who have no JWT.
Options: Use apiPost() from services/api.ts (the shared axios instance), or use plain fetch().
Chosen: Plain fetch() in both public form pages.
Why: The apiPost() function uses an axios instance that has a 401 interceptor which redirects to /login. Even though the backend public endpoints would never return 401, the interceptor is a fragile dependency for a page that exists outside the auth boundary. Plain fetch() is simpler, has no interceptors, and makes the auth-free intent of these pages explicit in the code. The trade-off is slightly more verbose error handling, which is acceptable for two isolated pages.

**Decision: ext-* CSS classes use hardcoded light colors; psub-* classes use CSS variables (August 6, 2026)**
Raised by: Project rule requires all new CSS classes to use CSS variables. External form pages are public-facing and do not have a dark mode setting.
Chosen: ext-* classes (external form pages) use hardcoded light colors. psub-* classes (PendingSubmissionsModal, which is inside the authenticated app) use CSS variables throughout.
Why: Public form pages at /external/risk and /external/incident are accessed by unauthenticated external users. They have no access to the app's data-theme attribute or the user's dark mode preference. Forcing CSS variables on these pages would produce correct colors in light mode (the :root variable values) but would not degrade gracefully if any future page-level styling differed. Hardcoding light colors on public forms is intentional and correct. The psub-* classes live inside the authenticated app where the theme system is active, so they correctly use CSS variables. The distinction is documented here so future contributors do not apply the variable rule universally to all new CSS without checking whether the component is inside or outside the app shell.

**Decision: URL format standardised for external submission forms (August 6, 2026)**
Raised by: Inconsistency discovered between ExternalLinkModal.tsx (/external/risk?workspace_id=) and IncidentExternalLinkModal.tsx (/submit-incident?workspace=). The two modals generated different URL formats using different query param names.
Chosen: Both external form routes use /external/{type}?workspace_id={tenantId}. Risk: /external/risk?workspace_id=. Incident: /external/incident?workspace_id=. IncidentExternalLinkModal.tsx corrected to match.
Why: A consistent URL format across both form types makes the routes predictable, documentation-friendly, and easier to share with administrators. The param name workspace_id matches the naming convention used on the risk form. The previous incident URL (/submit-incident?workspace=) would have silently broken when the route was first used since no such route existed in App.tsx.

**Decision: ItemRow component defined at module scope in PendingSubmissionsModal.tsx (August 6, 2026)**
Raised by: The per-submission item needed its own local state (showReturn, returnMsg, done) and its own mutation hook calls. Inline JSX inside the parent map() would define a new component function on every render.
Chosen: ItemRow is a named function component declared at module scope in the same file, above the PendingSubmissionsModal default export.
Why: Defining a component function inside another component body causes React to treat it as a new component type on every render, resetting all local state (showReturn, returnMsg, done) every time the parent re-renders. Module scope definition avoids this entirely. This also satisfies the Fast Refresh rule: React Fast Refresh requires that files export only components or only non-component values, and that all component functions be declared at module scope.

**Decision: JSONB Column[Any] boolean check rule applied to services/external.py (August 6, 2026)**
Raised by: Pylance errors on three lines in services/external.py after initial output. `dict(r.payload) if r.payload else {}` produced two errors: Column[Any] used in boolean context (Pylance rejects Column.__bool__), and dict() on Column[Any] returns dict[bytes, bytes] | dict[str, Any] which is not assignable to dict[str, Any].
Chosen: Replace `if r.payload` with `if r.payload is not None`. Add `# type: ignore[arg-type]` on each dict() call.
Why: This is the documented project rule for JSONB column reads. The `# type: ignore` is scoped to the single line only. The runtime behavior is unchanged since asyncpg always deserialises JSONB as dict[str, Any]. The rule is now reinforced in the NEXT SESSION STARTS WITH reminders in SMARTRISK_V2_BUILD.md to prevent recurrence in Phase 10 and beyond.

---

### Session: Phase 10 / 11 / 12 — Brief Engine, Audit Log, Scheduler (August 2026)

- Brief daily delta uses snapshots_daily JSONB per-day blob (one row per tenant per day). snapshot_data is a dict of {risk_id: {residual, band, control_eff, mitigation_status}}. This mirrors GAS SR_Daily_Snapshot sheet compressed into one JSONB blob per day. No new table or column needed.
- Brief suppression counts stored as brief_suppression key inside workspace_settings JSONB on the tenant. Same approach as all other brief settings. No separate suppression table.
- brief_last_sent stored as workspace_settings["brief_last_sent"] plain date string (yyyy-MM-dd). Duplicate send guard in job_brief_send compares this against today before sending.
- APScheduler uses AsyncIOScheduler which runs inside the FastAPI asyncio event loop. No thread pool executor needed. FastAPI lifespan asynccontextmanager is the startup/shutdown hook.
- purge_expired(db) in services/recycle.py takes only a session argument and purges all tenants in one pass. Scheduler calls it once per run, not once per tenant.
- Brief send-test endpoint gates on manage_settings (Owner only). Brief preview endpoint gates on manage_risks (all roles). Permission key "risks" does not exist in the JWT — correct keys are prefixed with manage_.
- AuditLog promoted to a dedicated page at /audit with its own sidebar entry. In GAS it was a sub-tab inside the Users view. v2 gives it a separate route for cleaner navigation and independent filtering.
- Phase 14 (Frontend Per Module) is closed without a dedicated session. Every page and component was built progressively across Phases 4 to 11. The checklist is fully satisfied.
- Pylance false positive on Settings() = BaseSettings() suppressed with # type: ignore[call-arg]. pydantic-settings populates required fields from the environment at runtime. This is not a real error.

---

### Session 11: Phase 13 Complete (August 6, 2026)

**Decision: Toast context extracted to src/utils/toastContext.ts (August 6, 2026)**
Raised by: Fast Refresh violation. Toast.tsx exported both ToastProvider (component) and ToastContext (non-component). React Fast Refresh requires files to export only components or only non-components.
Chosen: ToastContext and ToastFn type live in src/utils/toastContext.ts. Toast.tsx exports only ToastProvider. useToast.ts imports directly from utils.
Why: This is the documented project rule. Mixing component and non-component exports in one file breaks Fast Refresh and causes unstable hot reload. The utils directory is the correct location for context objects and type aliases.

**Decision: workspace_presence table uses raw SQL, no ORM model (August 6, 2026)**
Raised by: The presence feature requires two simple queries: an upsert on heartbeat and a filtered select on poll. A full ORM model adds boilerplate for no benefit.
Chosen: Both presence routes use sqlalchemy text() with named parameters. No models/presence.py file created.
Why: The presence table is ephemeral operational data, not domain data. Its rows are not related to any business entity beyond tenant and account IDs already in the JWT. The two queries are simple enough that raw SQL is more readable than ORM. This is consistent with how simple internal queries are handled elsewhere in the project.

**Decision: Presence poll window is 5 minutes (August 6, 2026)**
Raised by: GAS used CacheService (in-memory, GAS-specific) with no explicit expiry documented. v2 needs a concrete value.

---

## Session 12: August 7, 2026 — Settings Wiring, Risk Config, Import, Lookup Integrity

**Decision: Logo upload routed through FastAPI backend, not direct Supabase Storage from browser (August 7, 2026)**
Raised by: RLS policy violation on direct Supabase Storage upload from frontend
Root cause: The frontend Supabase client has no auth session because login goes through FastAPI, not Supabase Auth. The client is anonymous and the bucket INSERT policy requires authenticated.
Chosen: POST /api/v1/settings/logo accepts multipart file, backend uploads to Supabase Storage using SUPABASE_SERVICE_KEY (bypasses RLS), returns public URL
Why: Service role key is never exposed to the frontend. RLS policies on the bucket can remain as designed. The two-step flow (upload then save) is preserved. The previous Phase 8 decision to upload directly from browser was correct in theory but failed in practice because FastAPI-issued JWTs are not Supabase Auth sessions.
Rule: Any future Supabase Storage write from the frontend must go through a backend proxy endpoint using the service role key, not the anon key, unless the user is authenticated via Supabase Auth.

**Decision: Old logo is deleted from Supabase Storage when a new logo is uploaded (August 7, 2026)**
Raised by: Observation that re-uploading a logo left orphan files in the bucket
Chosen: upload_logo service function accepts old_logo_url as optional param. If present, _delete_logo_from_storage is called before the new upload. Delete is best-effort (wrapped in try/except) and never blocks the upload.
Why: The bucket is per-workspace. Orphan files accumulate silently and consume storage quota. Cleaning up on replace costs one extra HTTP call and keeps the bucket to one file per workspace. Best-effort approach is correct because a failed delete should never prevent a successful upload.

**Decision: passlib replaced with direct bcrypt for PIN hashing (August 7, 2026)**
Raised by: ValueError: password cannot be longer than 72 bytes on PIN save
Root cause: passlib 1.7.4 is incompatible with bcrypt 4.0+. The newer bcrypt raises an explicit ValueError instead of silently truncating. Passlib's internal transformation triggers this check even on a 6-digit PIN.
Chosen: Remove passlib CryptContext entirely from core/security.py. Call bcrypt.hashpw and bcrypt.checkpw directly. Hash format is identical ($2b$12$...) so existing stored PINs verify correctly.
Why: passlib 1.7.4 has not been updated since 2020 and has no official bcrypt 4.x compatibility fix. User account passwords go through Supabase Auth, not passlib. The only remaining use of passlib was PIN hashing, which is trivially replaced with two direct bcrypt calls.

**Decision: Risk Config (lookups) is the single source of truth for all risk and incident dropdowns (August 7, 2026)**
Raised by: RiskForm dropdowns were hardcoded constants, disconnected from the lookup system
Chosen: RiskForm, RiskRegister filter bar, and Incidents page all read exclusively from useLookups. Hardcoded CATEGORIES and TREATMENTS constants demoted to fallbacks used only when lookups are loading. Owner dropdown reads lookups.risk_owner, not workspace user accounts. A risk owner is not required to be a system user.
Why: The central source of truth model means an admin configures valid values once in Risk Config. Every form and filter reflects those values instantly. No code changes needed to add or remove a valid category or owner. The GAS version had the same intent but was never fully implemented in the v2 port.

**Decision: useLookups migrated from manual useState/useEffect to TanStack Query (August 7, 2026)**
Raised by: Import auto-add patched lookups in one component instance but other component instances (RiskForm, filter bar) did not update because each had its own isolated fetch state
Root cause: Manual useState/useEffect creates one independent state per component. No shared cache exists. A patch in ImportModal's useLookups instance is invisible to RiskForm's useLookups instance.
Chosen: useLookups now uses useQuery (key: ['lookups'], staleTime: 5 min, placeholderData: _DEFAULTS) and useMutation (onSuccess: queryClient.setQueryData). All instances share one cache entry. Any patch anywhere updates all consumers instantly.
Why: This is identical to the pattern used in useSettings. The fix is entirely in the hook. No call sites changed. placeholderData ensures dropdowns show sensible defaults during first fetch instead of rendering empty.

**Decision: Lookup chip deletion blocks or warns based on active usage in risks and incidents (August 7, 2026)**
Raised by: User request for data integrity on lookup deletion
Rules established:
- risk_owner: hard block if any active (non-deleted) risk has this owner. Cannot delete, no proceed option. User must reassign risks first.
- category and treatment: soft warning shows count of affected risks. User can proceed. Backend cascades affected risk rows to NULL on save.
- incident_category and incident_severity: soft warning shows count of affected incidents. User can proceed. Backend cascades affected incident rows to NULL on save.
- business_unit: no check. Not a direct column on risks or incidents in this schema.
Implementation: GET /api/v1/lookups/usage?field=X&value=Y returns count. Frontend checks on chip click before removing from local state. Block modal has no proceed button. Warn modal has Delete Anyway and Cancel. Cascade fires in patch_lookups service when saved values differ from old values.
Why: Owner accountability is the strongest integrity requirement in risk management. A risk without an owner has no accountable party. Blocking deletion forces proper reassignment. Category and treatment are classification labels where nulling is acceptable. The cascade-on-save approach means the UI always shows what will actually be saved, and the backend enforces the cascade atomically with the lookup update.

**Decision: Import deduplication uses description + category + owner as the uniqueness key (August 7, 2026)**
Raised by: User request to prevent duplicate risks on repeated import
Chosen: Triple-key (description.lower().strip(), category.lower().strip(), owner.lower().strip()). Checked at two levels: (1) intra-file: within the uploaded spreadsheet before sending to backend, (2) DB-level: against existing non-deleted risks for the tenant before inserting each row.
Why: Description alone is too aggressive. The same risk description can legitimately appear under different categories or owners. All three fields must match for a risk to be considered a duplicate. Normalised to lowercase and stripped of whitespace for comparison, but original casing is preserved in the stored record. Duplicates are counted and returned in BulkImportResult.duplicates, displayed separately from quota-skipped rows in the result screen.

**Decision: Unsaved changes banner added to all editable settings tabs (August 7, 2026)**
Raised by: User request after observing that changes could be made and navigated away from without saving
Chosen: UnsavedBanner component (src/components/settings/UnsavedBanner.tsx) renders at the top of any settings tab when isDirty is true. Contains a Save now CTA that calls the same handleSave as the bottom button. isDirty is a plain computed value (no useMemo) comparing form fields against saved settings data. Banner disappears immediately after a successful save.
Tabs covered: WorkspaceSettings (Brand and Appearance + Workspace Identity combined), LookupEditor (Risk Config), RolesTab, AITab, AlertsTab, BriefTab.
Tabs not covered: NotificationPrefs (per-field toggle pattern, no bulk form), BillingTab (read-only).
Why: The amber banner is the universally recognised unsaved-changes pattern (Shopify, Notion, WordPress). Having the Save CTA in the banner means the user never needs to scroll to save. The bottom Save button is kept for users who prefer to review before saving.

**Decision: 422 FastAPI validation errors are parsed and deduplicated before reaching the UI (August 7, 2026)**
Raised by: Import returning 422 with a wall of repeated logged_at date format errors filling the modal
Root cause: The axios interceptor only read error.response.data.error (our envelope format). FastAPI 422 returns detail: [...] not error: "...". Raw axios error propagated, importRisks caught it and returned null silently.
Chosen: Interceptor now detects status 422, reads detail array, deduplicates by field+message, caps at 4 unique errors, appends +N more suffix. importRisks re-throws after catching (with cause: e for ESLint) so ImportModal catch block fires.
Why: Showing 39 identical logged_at errors for 39 rows is useless. One deduplicated line "logged_at: invalid date format (39 rows)" is actionable. The re-throw change is the minimal fix to connect the error to the UI without restructuring the hook or the modal.

**Decision: Likelihood and impact_level dropdowns wired to lookups with numeric conversion (August 7, 2026)**
Raised by: SCALE = [1,2,3,4,5] was hardcoded in RiskForm, disconnected from lookups.likelihood and lookups.impact_level
Chosen: likelihoods and impacts derived from useLookups. FALLBACK_SCALE = ['1','2','3','4','5'] used while loading. Option value cast to Number(n) so controlled select matches v.likelihood and v.impact_score which are typed as number.
Caveat: If an admin changes likelihood values to non-numeric labels (e.g. Low/Medium/High), stored values would be NaN. Supporting non-numeric scales requires changing RiskFormValues.likelihood from number to string and updating the backend schema. Deferred. Default and expected use is numeric 1-5 scale.

**Decision: logged_at in BulkImportRow uses a flexible multi-format parser, returns None on failure (August 7, 2026)**
Raised by: Import failing 422 because spreadsheet date formats (MM/DD/YYYY, Excel serial) are not ISO 8601
Chosen: @field_validator on logged_at tries 9 common date formats then Excel serial number fallback. Returns None silently if nothing matches. Field is optional so None is always valid.
Why: logged_at is metadata, not a required field for risk validity. Blocking an entire import row because of a date format difference is wrong. The validator absorbs any parseable format and gracefully discards what it cannot understand. The nine formats cover every common date representation used by Nigerian, UK, US, and European users.
Chosen: A user is considered active if their last_seen is within the last 5 minutes. Heartbeat fires every 90 seconds. This gives a generous buffer (last_seen could be up to 90s stale before the next heartbeat) while keeping the active window short enough to remove departed users within one poll cycle after they leave.
Why: 5 minutes matches reasonable expectations for a collaborative awareness feature. A user who closes the tab will drop out of the strip within one 60-second poll cycle after their last_seen expires.

**Decision: usePresence accepts tenantId as a parameter (August 6, 2026)**
Raised by: Presence poll was getting 401 in server logs. Root cause: the 60-second poll interval continued to fire after logout() cleared the auth store but before the full page navigation completed. The axios error interceptor caught the 401 and triggered a redundant logout redirect.
Chosen: usePresence(tenantId: string) accepts tenantId as a parameter and adds it as a useEffect dependency. When tenantId becomes empty string (auth store cleared on logout), the cleanup function runs, intervals are cleared, and the new effect early-returns. No presence request fires without a valid tenantId.
Why: The dependency array change is the minimal correct fix. It also correctly handles workspace switching: when tenantId changes, old intervals clear and new ones start for the new workspace's data.

**Decision: Inactivity logout uses client-side timer with silent token refresh (August 6, 2026)**
Raised by: The original design logged users out after 15 minutes regardless of activity (JWT expiry with no refresh). Users complained of being logged out mid-session.
Chosen: useInactivityLogout hook tracks activity via document event listeners (click, keydown, mousemove, touchstart), throttled to 5-second intervals. Token is silently refreshed via POST /api/v1/auth/refresh every 10 minutes of activity. Warning banner appears at T-60s. Logout fires at T+0 (15 minutes of true inactivity).
Why: The existing /api/v1/auth/refresh endpoint and httpOnly refresh token cookie handle the token renewal correctly. No backend changes needed. The 10-minute refresh gap (REFRESH_GAP_MS) is always less than the 15-minute access token lifetime, ensuring active users never hit a 401 mid-session. ACCESS_TOKEN_EXPIRE_MINUTES=15 is intentionally unchanged. The 7-day rolling refresh token ensures users who visit at least once a week never need to log back in.

**Decision: Switch workspace and Add workspace always visible, disabled on TRIAL (August 6, 2026)**
Raised by: On TRIAL plan, workspace buttons were hidden entirely (workspaces.length > 1 gate). Users on trial could not see the upgrade affordance.
Chosen: Both buttons always render. Both are disabled with pointer-events blocked and opacity reduced (via existing .btn:disabled rule) when claims.plan === 'TRIAL'. title attribute shows upgrade explanation on hover.
Why: Visible-but-disabled is the correct pattern for features that require an upgrade. Hidden features do not communicate that the capability exists. The backend already enforces workspace creation limits, so the frontend disable is a UX hint, not a security gate.

**Decision: Get Started drawer uses localStorage state keyed by tenantId (August 6, 2026)**
Raised by: GAS keyed Get Started state by SHEET_ID. v2 equivalent is the tenantId (active_tenant_id from JWT claims).
Chosen: Three localStorage keys per workspace: gs_steps_{tenantId} (step completion state), gs_seen_{tenantId} (first visit seen flag), gs_never_{tenantId} (never-show-again flag). State reads happen in the useState lazy initializer (not a useEffect) to avoid the synchronous setState lint error. The GetStartedDrawer component receives key={tenantId} in Topbar so it fully remounts on workspace switch, re-running the lazy initializer with the new tenant's data.
Why: Per-tenant keying is correct for a multi-workspace product. A user who completes onboarding in workspace A should still see the onboarding flow for a new workspace B. The lazy initializer pattern satisfies the React rules around synchronous setState and avoids a redundant useEffect.

Note for Phase 13: Frameworks (/frameworks) and Help (/help) routes are now complete. Remaining Phase 13 items are 404 page, toast notification system, global loading state, and theme toggle.

---

### Session 12: Phase 15 Responsive Pass (August 7, 2026)

**Decision: Mobile sidebar content requires app.mob-open override for 980px global rule (August 7, 2026)**
Raised by: Screenshot showing mobile sidebar open with icons only, no labels or workspace name.
Root cause: @media (max-width: 980px) hides .brand-info, .nav-label, .sidebar-foot globally. The 640px rules only restored them for app.sidebar-collapsed, not for app.mob-open. So when the hamburger opens the sidebar, the content stays hidden.
Chosen: Add app.mob-open overrides for all hidden elements inside the 640px block. Restores brand-info, nav-label, sidebar-foot, pill, brand layout, brand-mark dimensions, and nav-item layout.
Why: The 980px rule collapses the sidebar to icon-only for tablet by hiding text. On mobile, the sidebar becomes a full-width overlay and must show all content regardless of whether sidebar-collapsed is also on the app element. The mob-open class signals this intent.

**Decision: Workspace switcher consolidated from two buttons to one dropdown (August 7, 2026)**
Raised by: User request to consolidate Switch workspace and Add workspace into a single dropdown.
Chosen: Single "Workspace" static label button with chevron opens a dropdown containing both actions. wsOpen state and wsRef added. Existing click-outside useEffect extended to cover both menus with one listener. topbar-dd-wrap class replaces both position:relative inline style wrappers in the topbar.
Why: Two separate buttons in the topbar consumed significant horizontal space. A dropdown is the standard pattern for grouped actions. The static label "Workspace" was chosen over the dynamic workspace name since the name is already shown in the crumbs below the page title.

**Decision: dl-modal padding moved to dl-modal-pad inner wrapper (August 7, 2026)**
Raised by: dl-modal.md and dl-modal.xs stripped all padding on mobile via the bottom-sheet override, leaving content flush against modal edges.
Chosen: Remove padding from dl-modal.md and dl-modal.xs CSS definitions. Add dl-modal-pad class with padding: 16px 20px 20px. Content sections go inside dl-modal-pad inside dl-modal-bd. The modal container never has padding.
Why: When padding is on the container, the mobile override (padding: 0) removes it. When padding is on an inner wrapper child, the mobile override never touches it. Content remains padded at all screen sizes. This is the same pattern as modal-bd vs modal-backdrop in the existing modal system.

**Decision: RiskSection insight popups converted to bottom sheets via dl-modal pattern (August 7, 2026)**
Raised by: Screenshot showing PressureModal as a centered floating box on mobile, not a bottom sheet. Also all inline styles with no dark mode support.
Chosen: PressureModal, DistributionModal, IncidentUpsellModal all converted to dl-modal-back z-top with dl-modal.md or dl-modal.xs. Sticky header via dl-modal-hd. Scrollable body via dl-modal-bd. Content padding via dl-modal-pad. All section labels use dl-section-lbl navy. All panels use dl-panel and dl-panel-row.
Why: The setup document requires full-screen or bottom-sheet modals on mobile. The dl-modal classes handle the responsive conversion automatically. Section labels use var(--navy) via the CSS class instead of hardcoded #1F2854, fixing dark mode.

**Decision: rs-ghost-btn replaces JS onMouseEnter/onMouseLeave for hover color (August 7, 2026)**
Raised by: View insights and View all buttons used JS event handlers to swap color on hover. On touch devices these events fire incorrectly or not at all.
Chosen: rs-ghost-btn class with CSS :hover rule (color: var(--navy)) replaces both buttons. JS handlers removed entirely.
Why: CSS :hover is the correct mechanism for hover state. JS handlers for visual state changes are a known touch device anti-pattern and a rules violation (dynamic visual changes via CSS class toggle, not style properties on elements).

**Decision: filter-bar wraps at 900px not 640px (August 7, 2026)**
Raised by: At 768px with sidebar collapsed to 84px, content area is approximately 684px. Five filter fields at min-width:140px each require 700px minimum plus gaps, causing horizontal overflow with flex-wrap:nowrap.
Chosen: Add @media (max-width: 900px) { .filter-bar { flex-wrap: wrap; } .filter-field { flex: 1 1 calc(50% - 6px); } }.
Why: The existing 640px override was too late. At 768px (tablet), the filter bar already overflows. 900px catches the range where sidebar is 84px and content is ~816px, giving the filter bar enough room to wrap cleanly to two columns before becoming single-column at 640px.

**Decision: rb-grid canvas column reordered first on tablet and mobile via CSS order (August 7, 2026)**
Raised by: rb-grid collapses to single column at 1024px in DOM order: Block Library, Canvas, Settings. Users must scroll past the entire library to reach the canvas on tablet and mobile.
Chosen: CSS order property at max-width:1024px. rb-left: order:2, rb-canvas-wrap: order:1, rb-settings: order:3.

---

### Session: Risk Matrix Config, Scoring Bands, Filter-Responsive Stats (August 10, 2026)

**Decision: workspace_matrix_config as a dedicated table, not JSONB on tenants (August 10, 2026)**
Raised by: Where to store per-workspace matrix config (band thresholds, scale, labels).
Chosen: Dedicated table workspace_matrix_config with one row per tenant, unique constraint on tenant_id. Seeded with GAS-correct defaults on workspace creation and for all existing tenants via migration.
Why: The scoring engine reads this on every risk write. A clean indexed table with typed columns is faster to query, easier to validate in Pydantic, and simpler to extend than a JSONB blob on the tenants row. Follows the existing pattern of separate service tables.

**Decision: GAS scoring thresholds (5/10/17) replace the incorrect backend constants (6/12/20) (August 10, 2026)**
Raised by: Discrepancy found between services/risk.py (_LEVEL_MEDIUM=6, _LEVEL_HIGH=12, _LEVEL_CRITICAL=20) and GAS View_Frameworks.html (Low 1-4, Medium 5-9, High 10-16, Critical 17-25).
Chosen: GAS thresholds are the source of truth. _LEVEL_* constants removed. _score() now reads from MatrixConfig. Fallback (when config unavailable) uses GAS values: medium_min=5, high_min=10, critical_min=17.
Why: GAS is the production system clients are already familiar with. The backend constants were wrong from the start. Correcting them as part of this migration is the right time since all risks are being re-scored anyway.

**Decision: level_index (int 1-5) stored on risk as positional signal for badge colors (August 10, 2026)**
Raised by: Custom band labels (e.g. "Severe" instead of "Critical") break all string-based badge color mappings across RiskTable, RiskDetailModal, report service, and dashboard service.
Chosen: level_index (1=lowest, up to band_count=highest) stored on risk at scoring time. All badge color rendering uses levelIndexClass(level_index) instead of matching the level string. The level field stores the display label. is_elevated boolean also stored at scoring time.
Why: String matching is fragile for a configurable system. Positional index is label-agnostic and remains correct regardless of what users name their bands. This is the same pattern already established for level_index in Phase 16 scope.

**Decision: is_elevated boolean stored on risk, formula max(band_count-1, 2) (August 10, 2026)**
Raised by: Dashboard KPI and report service need to identify "elevated" risks without knowing each tenant's band count at query time.
Chosen: is_elevated pre-computed at scoring time and stored on the risk row. Formula: elevated_threshold = max(band_count - 1, 2). For 5-band: index >= 4 (Critical + Extreme). For 4-band: index >= 3 (High + Critical). For 3-band: index >= 2 (top 2). For 2-band: index >= 2 (top band only).
Why: Avoids a join to workspace_matrix_config on every dashboard and report query. The formula is the cleanest general rule: always the top 2 bands are elevated, except for 2-band where only the single top band qualifies.

**Decision: likelihood and impact_level removed from LookupEditor (August 10, 2026)**
Raised by: LookupEditor allowed users to edit likelihood and impact_level arrays, which conflicted with the matrix config owning the scale.
Chosen: Both fields removed from LOOKUP_KEYS, LOOKUP_LABELS, schemas/lookup.py, services/lookup.py. DB columns preserved (no drop migration). RiskForm now generates scale options from matrix config (1..n) instead of lookup arrays.
Why: Two sources of truth for the same data is an error surface. Matrix config is the correct owner. DB columns are left in place to avoid a potentially risky migration with no user-facing benefit.

**Decision: re-score all workspace risks synchronously on matrix config save (August 10, 2026)**
Raised by: When band thresholds or labels change, existing risks carry stale level values.
Chosen: Single bulk SQL UPDATE in update_config sets level, level_index, and is_elevated for all active risks in one statement. No Python loop. Block save if any risk has likelihood or impact_score above the new scale dimensions.
Why: At the 1000-risk workspace cap, a single SQL UPDATE completes in milliseconds. Synchronous re-score keeps the register consistent immediately. The hard block on out-of-range scores prevents silent data corruption when the scale shrinks.

**Decision: band count ceiling extended to 5, default remains 4 (August 10, 2026)**
Raised by: Client requirement for 5 severity bands. Existing ceiling was 4.
Chosen: band_count accepts 2-5. Band 5 named Extreme, color deep purple #6b21a8. Added via migration 020 (band_extreme_min, band_extreme_max, band_5_label). All scoring, validation, bulk SQL, and frontend updated to handle index 5.
Why: The additive nature of the implementation (one more entry in band_defs, BANDS, BAND_MINS, BAND_MAXS, levelIndexClass, levelBadgeClass) made the extension low risk. 5 bands covers every known GRC framework in use by current clients.

**Decision: stat cards pass active register filters to /api/v1/risks/stats (August 10, 2026)**
Raised by: Stat cards fetched from the unfiltered register regardless of active filter state. Filtering by "Financial" showed global totals, not Financial-only totals.
Chosen: get_stats() backend accepts category, level, treatment, owner, search as optional query params and applies the same WHERE chain as list_risks. Stats useEffect in RiskRegister passes active filter state and re-runs on every filter change. cancelled guard prevents stale setState on rapid filter changes.
Why: Stat cards are contextual KPIs. When a filter is active, the user expects the cards to reflect that context. The backend already had the filter logic in list_risks; wiring it to stats was additive only.

**Decision: risk level filter in register reads band labels from matrix config (August 10, 2026)**
Raised by: Level filter dropdown had hardcoded options: Critical, High, Medium, Low. Custom labels and variable band count make these immediately wrong.
Chosen: useMatrix hook imported in RiskRegister. Level filter options generated from band_count (highest index first) using band_{n}_label fields. Fallback to four default labels while matrix config is loading.
Why: The filter value is compared against risk.level in the backend, and risk.level now stores the custom display label. The filter options must match those stored values exactly.

**Decision: workspace-driven, token-baked permission enforcement with perm_version invalidation (August 11, 2026)**
Raised by: RolesTab in Settings saved perm_* fields to workspace_settings JSONB but _ROLE_DEFAULTS in services/auth.py was hardcoded. Permission matrix changes had zero enforcement effect.
Chosen: _ROLE_DEFAULTS removed. _role_permissions() reads perm_* fields from tenant.workspace_settings at token build time. _PERM_DEFAULTS provides fallback for fresh workspaces. perm_version INTEGER column added to tenants table. update_settings increments perm_version whenever any perm_* key is saved. perm_version is baked into the JWT. Per-member permissions JSONB still overrides role defaults.
Why: Per-request DB enforcement on every protected route adds a DB read at every API call and does not scale. Token-baked permissions are stateless, work at the edge, and are horizontally scalable. The 15-minute token expiry plus 10-minute silent refresh cycle means permission changes propagate within one refresh cycle without forced logout. perm_version is the future invalidation primitive for SSO and enterprise RBAC.

**Decision: member deactivation writes DEACTIVATED not INACTIVE (August 11, 2026)**
Raised by: services/user.py wrote member.status = "INACTIVE". GAS contract, frontend filter value, and StatusBadge all use "DEACTIVATED". Status filter was dead for all deactivated members.
Chosen: Changed to "DEACTIVATED" in deactivate_member. Single character change, no migration needed as no existing rows carry "INACTIVE" in production.
Why: The GAS is the authoritative contract for status string values. The frontend filter and badge already used "DEACTIVATED". The backend was the outlier.

**Decision: invite email is fire-and-forget, never blocks the add_member transaction (August 11, 2026)**
Raised by: Email delivery failures (Resend API key misconfigured, rate limit, invalid address) should not roll back a successful member addition.
Chosen: send_invite_email called after db.flush() inside try/except in add_member. Exception caught and logged as warning. Member record is committed regardless of email outcome.
Why: The DB write is the authoritative action. Email is a notification. These must never be coupled. The invited member still exists and can log in even if the email fails. The warning log surfaces delivery issues without surfacing them to the API caller.

**Decision: AI settings wired via get_ai_config() fetched at call time, not injected at app startup (August 11, 2026)**
Raised by: All five AI settings (ai_enabled, ai_model, ai_confidence, ai_auto_run, ai_policy) were persisted to workspace_settings JSONB and returned by the settings API but ignored by every AI service. Services used module-level constants for model and system prompt.
Chosen: get_ai_config(db, tenant_id) added to services/settings.py. Returns AIConfig TypedDict with enabled, model, confidence, policy, auto_run. Each AI service fetches this at the top of every AI function call. All module-level _MODEL constants removed from ai_risk, ai_incident, and ai_report services.
Why: Per-call fetch ensures settings changes take effect on the next request without any restart or cache invalidation. The fetch is a single indexed SELECT on the tenant row, already warm in the Postgres buffer cache for active workspaces. The alternative (injecting settings at startup or middleware) would require cache invalidation logic and couples AI config to the request pipeline.

**Decision: ai_policy injected into system prompt between persona and formatting rules, not user prompt (August 11, 2026)**
Raised by: Policy text must govern AI behaviour without overriding structured output formatting rules.
Chosen: For risk and incident AI, policy appended to system prompt after the base system instruction. For report AI, policy injected between the per-block persona system prompt and _FORMATTING_RULES. User prompts are unchanged.
Why: System prompt is the correct layer for governance instructions. Formatting rules are placed last so they take final precedence over any policy instruction that conflicts (e.g. a policy saying "use bullet points" cannot override the plain text formatting rule). Policy excluded from suggest_category and suggest_severity calls because those must return an exact value from a fixed list.

**Decision: ai_policy_config stored as four flat JSONB keys alongside assembled ai_policy string (August 11, 2026)**
Raised by: Structured policy builder UI requires state restoration on page reload. Storing only the assembled string makes it impossible to reconstruct which chips were selected.
Chosen: Four additional keys in workspace_settings JSONB: ai_policy_industry, ai_policy_tone, ai_policy_sensitivity (comma-joined flag keys), ai_policy_extra. On save, frontend assembles ai_policy string from these and sends all five fields in one PATCH. AI services read only ai_policy. Policy config keys are UI metadata only.
Why: No schema migration needed (JSONB absorbs new keys). AI services remain decoupled from UI structure. Flat keys follow the existing pattern for all other settings fields. Single PATCH avoids two round trips.

**Decision: confidence value standardised to assertive throughout, aggressive retired (August 11, 2026)**
Raised by: Settings UI stored assertive. AIInsightRequest schema validated against aggressive. CONF_HINTS in AIModal used aggressive. Mismatch meant the confidence fallback from workspace settings would fail Pydantic validation on every auto-run call.
Chosen: Standardised to assertive everywhere: schema validator, _CONFIDENCE_LINES dict key, AIModal option value and CONF_HINTS key, frontend TypeScript confidence union type.
Why: Assertive is the correct term for a GRC product. Aggressive carried an inappropriate connotation. The settings UI was already correct; the backend and modal were the outliers.

**Decision: auto-run AI on new risk uses FastAPI BackgroundTasks with its own session (August 11, 2026)**
Raised by: ai_auto_run setting had no enforcement. The create_risk route session closes when the HTTP response is sent, so inline AI execution would either delay the response or run against a closed session.
Chosen: BackgroundTasks added to create_risk route. _auto_run_ai background function opens its own AsyncSessionLocal session, fetches ai_cfg, returns immediately if disabled or auto_run off, calls generate_insights for the single new risk, commits its own session. Failures logged silently and never surface to the caller.
Why: Background tasks run after the response is sent, so the create_risk response is always instant regardless of AI latency. The function owns its session lifecycle cleanly. Haiku model keeps single-risk generation under two seconds in typical conditions.

**Decision: band_extreme_min and band_extreme_max added to MatrixConfigResponse (August 11, 2026)**
Raised by: Band 5 (Extreme) range inputs always showed empty on settings load. Band 1-4 ranges restored correctly.
Root cause: MatrixConfigResponse was missing band_extreme_min and band_extreme_max. The ORM model had both columns. MatrixConfigUpdate had both fields. The API omitted them from the response. Frontend spread ({ ...query.data }) landed undefined on these two form fields, overwriting the MATRIX_DEFAULTS values.
Chosen: Both fields added to MatrixConfigResponse. Two lines. No migration, no service change.
Why: The model already persisted the values correctly. The schema was the sole gap.

**Decision: module gating deferred, flagged as first item in Phase 16 checklist (August 11, 2026)**
Raised by: Full gap analysis completed this session. The setup document defines module gating rules (Section 12) but nothing enforces them in v2. All routes accessible regardless of modules. Sidebar shows all nav items. Report builder shows all 20 blocks. Dashboard renders all sections. LookupEditor shows all taxonomy keys.
Gap surfaces identified: backend missing require_module dependency; Sidebar nav ungated; App.tsx routes ungated; report block selector shows incident blocks to risk-only workspaces; dashboard incident section visible to risk-only; LookupEditor shows incident taxonomy keys to risk-only; AI auto-run field visible to incident-only.
Chosen: Not built this session. Flagged as first item in Phase 16 checklist with full surface list documented.
Why: Module gating is many shallow, well-contained changes once the backend dependency and frontend useModules utility are in place. The active workstream (AI settings wiring, bug fixes) was higher priority. Documenting the full surface now ensures no gaps are missed when the work begins.

Why: DOM order stays unchanged for accessibility and tab order. CSS order only affects visual rendering. Canvas-first is the correct priority on narrow screens since it is the primary build surface.

---

### Session: Audit Log, Settings Restructure, Invite Flow, Remove Member (August 12, 2026)

**Decision: require_permission("risks") is not a valid permission key (August 12, 2026)**
Raised by: Audit log returning 403 for all roles after the 403 fix was applied.
Root cause: `routes/audit.py` used `require_permission("risks")`. Valid token keys are manage_risks, manage_incidents, generate_ai, print_reports, manage_users, manage_settings, review_resolve. "risks" matches nothing, so the permission check always fails.
Chosen: Changed to `require_permission("manage_risks")` on both the list route and the CSV export route. manage_risks is True for Owner and Manager by default, False for Analyst, which matches the intended access level.
Why: One-character-group fix, no schema change.

---

### Session 17: August 17, 2026 — Hardening, Performance, Reliability

**Decision: 401 interceptor retries token refresh before logout (August 17, 2026)**
Raised by: Users randomly kicked to login screen mid-session when access token expired.
Root cause: services_api.ts 401 handler immediately called logout() and redirected. No refresh attempt. Any background fetch (TanStack Query refetch, presence heartbeat, dashboard interval) firing on an expired token caused immediate logout.
Chosen: _attemptRefresh() tries POST /api/v1/auth/refresh first. Shared _refreshPromise prevents concurrent refresh races when multiple requests fail simultaneously. Original request retried with new token on success. Logout only fires if refresh itself returns 401 or fails.
Why: Refresh cookie lives 7 days. Access token is 15 minutes. The gap is intentional but the interceptor was never built to bridge it. This is the standard pattern for short-lived access tokens with long-lived refresh cookies.

**Decision: dashboard queries parallelised with asyncio.gather and isolated sessions (August 17, 2026)**
Raised by: Dashboard fired 13 sequential DB round trips. At 15-30ms per hop to Supabase, total latency was 195-390ms before response.
Chosen: _run() helper creates a fresh AsyncSessionLocal session per sub-function. asyncio.gather runs all 13 concurrently. pool_size raised from 5 (default) to 10, max_overflow=5 to support concurrent connections.
Why: asyncpg does not allow concurrent queries on the same connection. Separate sessions are the only way to achieve true parallelism. Each sub-function is fully independent (no result dependencies between them). _build_attention runs after gather since it needs kpis and incident_health.

**Decision: APScheduler Postgres job store reverted (August 17, 2026)**
Raised by: Phase 16 checklist item: Postgres job store for scheduler resilience.
Attempted: SQLAlchemyJobStore from apscheduler.jobstores.sqlalchemy with psycopg2-binary.
Failure: SQLAlchemy 2.0 raises MissingGreenlet when SQLAlchemyJobStore calls metadata.create_all() synchronously inside FastAPI's async lifespan context.
Chosen: MemoryJobStore retained. APScheduler 4.x has native async support and would solve this cleanly but is a breaking API change from 3.x.
Why: The workaround (run_sync in thread executor) adds complexity that exceeds the benefit for five cron-style jobs with fixed schedules. If the server restarts, jobs resume at their next scheduled time with no data loss. Flag APScheduler 4.x upgrade for a dedicated future session.

**Decision: useRisks and useIncidents migrated from raw useState to TanStack Query (August 17, 2026)**
Raised by: Both hooks used imperative fetch() calls with no caching. Every page visit and every filter change fired a fresh network request. No deduplication, no background updates, no cache.
Chosen: useQuery with parameterised queryKey drives list fetching. keepPreviousData keeps previous page visible during pagination. useMutation per operation with onSuccess invalidation. Adapter functions (create, update, remove) preserve existing call signatures so modal code required only surgical changes. dataUpdatedAt exposed from useRisks to drive the stats useEffect dependency.
Why: TanStack Query ownership means the same filter combination is instant on revisit. Mutations automatically trigger background refetch of only the current query. The refreshKey integer pattern is eliminated entirely. keepPreviousData makes pagination feel instant.

**Decision: IncidentDetailDrawer onDeleted prop changed to () => void (August 17, 2026)**
Raised by: Incidents.handleDeleted was calling remove(id) after the drawer already called incidentsApi.deleteIncident() directly, causing a double DELETE against an already-deleted record.
Chosen: onDeleted prop type changed from (id: string) => void to () => void. handleDeleted uses qc.invalidateQueries instead of remove(). Drawer call site updated to onDeleted() with no argument.
Why: The drawer owns the delete API call. The parent only needs to know it happened so it can invalidate the cache. Passing the ID implies the parent should act on it, which caused the double-delete bug.

**Decision: ServerError added to exception system (August 17, 2026)**
Raised by: routes_reports.py contained 15 raise HTTPException() calls returning {"detail": "..."} instead of the {"data": null, "error": "...", "meta": {}} envelope. Frontend interceptor could not read these.
Chosen: ServerError class added to core_exceptions.py. Registered in _EXCEPTION_MAP at status 500. All 15 HTTPException raises replaced with ServerError, ValidationError, or ResourceNotFoundError. HTTPException removed from routes_reports.py and routes_external.py imports entirely.
Why: Every route in the system now speaks the same language. The frontend reads error.response?.data?.error everywhere consistently without format-specific fallbacks.

**Decision: control effectiveness scale corrected to 1-5 (August 17, 2026)**
Raised by: RiskForm showed 10%/20%/.../100% dropdown. GAS production system uses 1-5 numeric scale stored in the Lookups sheet. DashboardService.gs confirms numeric values with .map(x => Number(x)).filter(x => !isNaN(x) && x > 0).
Chosen: CTRL_EFF constant in RiskForm changed to 1/2/3/4/5 with None (0) option. schemas_risk.py validation changed from le=100 to le=5 on RiskCreate, RiskUpdate, and the third carrying schema. No migration needed (Integer column, no DB constraint).
Why: V2 must match GAS data. GAS stores 1-5. The percentage scale was invented during initial V2 build without reading the GAS source.

**Decision: lazy loading for 8 frontend pages (August 17, 2026)**
Raised by: All pages loaded in one JS bundle. ReportBuilder (recharts, PDF logic, block canvas) and Settings (matrix editor, lookup editor, color picker) significantly inflate initial bundle size.
Chosen: ReportBuilder, Settings, Frameworks, Help, AuditLog, Users, ExternalRisk, ExternalIncident converted to React.lazy(). Dashboard, RiskRegister, Incidents remain eager (most-visited pages). Auth pages remain eager (small, entry point). Suspense boundary inside PageShell so sidebar and topbar stay visible during chunk load.
Why: Vite automatically code-splits on dynamic import(). First meaningful paint for Dashboard-landing users no longer pays the cost of ReportBuilder and Settings. Estimated 30-50% initial bundle reduction. The valid key set is defined in services/auth.py _PERM_MAP and must be the sole reference for all future permission gate strings.

**Decision: paginated API responses must use direct api.get, not apiGet (August 12, 2026)**
Raised by: Audit log table always showed 0 entries despite data existing in the database.
Root cause: `apiGet<T>` returns `res.data.data` — the inner data field only. For paginated endpoints the envelope is `{ data: [...], error: null, meta: { total, page, page_size } }`. Calling `apiGet<AuditListResponse>` returns only the array, discarding meta. The hook typed the result as `AuditListResponse = { data: AuditEntry[], meta: {...} }` so `data.data` resolved to undefined at runtime.
Chosen: Replace `apiGet` with `api.get<PaginatedResponse<T>>` and manually read both `res.data.data` and `res.data.meta`. This is the same pattern already used in `services/risks.ts listRisks`.
Why: `apiGet` is correct for simple non-paginated responses. Paginated responses need the full envelope. `PaginatedResponse<T>` already exists in `types/api.ts`. Rule: any hook that needs both items and total/page data must use `api.get` directly.

**Decision: CSV export uses authenticated blob download, not window.open (August 12, 2026)**
Raised by: Export CSV button produced no file. In dev it hit the Vite dev server without the auth header. In production it navigated to the frontend domain entirely.
Root cause: `window.open(relativeUrl)` is a browser navigation. It cannot send the `Authorization: Bearer` header that `require_permission` checks.
Chosen: `api.get(url, { responseType: "blob" })` then `URL.createObjectURL` and a programmatic anchor click. The axios interceptor attaches the token header. This is safe in a first-party document context (not a GAS iframe).
Why: Authenticated file downloads require the token. The axios instance already has the interceptor. Blob download is the standard pattern for this case throughout the project.

**Decision: Alerts tab removed from Settings, My Notifications merged into Risk Brief (August 12, 2026)**
Raised by: Product decision to consolidate Settings from 9 tabs to 7. Alerts tab removed entirely. My Notifications tab content (brief_frequency, opted_out) moved into Risk Brief tab.
Chosen: AlertsTab function deleted. alerts and notif entries removed from TABS array and their panel divs removed. NotificationPrefs component rendered inside BriefTab as a final section after Send Test Brief. NotificationPrefs title updated to "My Brief Preferences". Alert fields (thresholds, recipients, digest) remain in backend schema and database but are no longer exposed in the UI.
Why: Alerts and notification routing are not yet connected to live email dispatch logic. Removing them reduces UI surface that cannot yet deliver value. The Risk Brief tab is the correct logical home for per-user brief frequency preferences since they are brief-specific controls.

**Decision: Send Test Brief bypasses brief_enabled guard via force_enabled parameter (August 12, 2026)**
Raised by: Clicking Send Test Brief when Brief Status is Off returned "Brief not enabled" error instead of sending the test.
Root cause: `build_brief_payload` returns `ok=False, skip=True` when `brief_enabled != "on"`. The send-test route checked `payload.ok` and returned the error to the frontend. The GAS reference explicitly forced `briefEnabled: 'on'` for test sends.
Chosen: `force_enabled: bool = False` added to `build_brief_payload`. Guard changed to `if not force_enabled and ...`. The send-test route passes `force_enabled=True`. All other callers (scheduler) pass the default False.
Why: Test sends are explicitly intended to work regardless of whether the workspace has enabled the live brief schedule. Isolating the bypass to a single parameter keeps the scheduler behaviour unchanged.

**Decision: audit gaps for PERMANENT_DELETE, APPROVE, RETURN closed immediately (August 12, 2026)**
Raised by: Three categories of actions produced no audit trail despite GAS logging all of them.
Chosen: `permanent_delete` in services/recycle.py gains a `deleted_by` parameter and writes a PERMANENT_DELETE entry. `approve_submission` and `return_submission` in services/external.py each write their respective action after the status flush, inside the transaction, before the non-blocking email block. COMM action has no V2 function yet, nothing to log.
Why: The audit log is a compliance feature. Gaps in coverage for destructive actions (permanent delete, submission decisions) undermine its purpose. All three fixes were targeted inserts with no schema change. The rule going forward: every destructive or governance action that modifies data permanently must write an audit entry.

**Decision: B2B invite uses custom JWT token via Resend, no Supabase invite email (August 12, 2026)**
Raised by: The existing invite flow sent an informational email linking to the GAS v1 app. Invited users could not log in because no Supabase auth record was created.
Chosen: Custom JWT invite token (type=invite, 48h expiry, signed with JWT_SECRET) generated in add_member. Token embedded in invite link sent via Resend: `{FRONTEND_URL}/accept-invite?token={token}`. Frontend AcceptInvite page validates the token, shows password setup for new users or sign-in redirect for existing users. accept_invite backend creates Supabase user via `admin.create_user` with `email_confirm=True`, stores supabase_uid, signs in, returns a workspace token directly. No Supabase invite email fired at any point.
Why: Resend-only keeps the email fully branded and under our control. Supabase invite emails use Supabase's template system and would duplicate the Resend email. The custom JWT approach follows the same pattern as the existing reset-password flow and requires no additional infrastructure. `email_confirm=True` skips email verification because the user proved ownership by clicking the invite link.

**Decision: supabase_uid column added to accounts to distinguish registered users from invite placeholders (August 12, 2026)**
Raised by: `add_member` creates a placeholder Account row with no Supabase auth record. Normal registration also creates an Account row but with a Supabase auth record. Without a distinguishing field, `validate_invite` cannot tell which case it is.
Chosen: `supabase_uid TEXT UNIQUE NULLABLE` added to accounts via migration 026. Set during normal `register()` from `result.user.id`. Set during `accept_invite` after `admin.create_user`. NULL means the account is a placeholder with no Supabase credentials yet.
Why: The alternative (querying Supabase's user list by email) requires a paginated admin API call that is expensive and not guaranteed to be consistent. A local nullable column is a single indexed read. NULL/NOT NULL is an unambiguous signal. UNIQUE constraint prevents duplicate Supabase UID assignments.

**Decision: password chosen over magic link for invited users (August 12, 2026)**
Raised by: Architecture decision required before building the accept-invite flow.
Chosen: Password. Invited users set a password on first access via the AcceptInvite page.
Why: GRC users open the app daily for the risk brief, incident reviews, and governance actions. Magic links expire and require a new link on every session once expired. For a consumer app this is a minor friction. For a B2B compliance tool where analysts log in at 7am to review overnight briefs, a failed magic link blocks a governance workflow. Password authentication is the correct choice for a tool with daily recurring professional use.

**Decision: re-invite after removal correctly handled by existing flow without code changes (August 12, 2026)**
Raised by: Question of whether removing then re-adding a member sends a fresh invite and works cleanly.
Analysis: `remove_member` deletes the WorkspaceMember row. `add_member` on re-invite finds the existing Account, creates a new WorkspaceMember, generates a fresh 48h invite token, sends a new Resend email. If the user had not previously accepted (no supabase_uid): `accept_invite` creates a Supabase user normally. If the user had previously accepted (supabase_uid set): `validate_invite` detects `is_existing_user=True` and the page redirects them to sign in with their existing password, where the new workspace appears in their picker.
Chosen: No code change. Flow handles both cases correctly as built.
Why: The Account row persists after WorkspaceMember deletion. supabase_uid presence is the authoritative flag for credential state. The invite token is stateless and time-bounded, so re-generating one is trivially safe.

**Decision: remove member is distinct from deactivate, permanently deletes WorkspaceMember row (August 12, 2026)**
Raised by: Request to add a Remove button to the Edit User modal alongside Deactivate/Reactivate.
Chosen: New `remove_member` service function deletes the WorkspaceMember row. New `DELETE /{member_id}/remove` route added, distinct from `DELETE /{member_id}` which deactivates. token_version bumped on removal to cut the active session within 15 minutes. REMOVE_USER audit entry written. Cannot remove yourself or the last Owner. Frontend: `useRemoveUser` hook added, separate `confirmRemove` state in EditModal to prevent interference with deactivate confirm state, two-step confirm pattern matches deactivate.
Why: Deactivate is reversible (Reactivate undoes it). Remove is permanent and appropriate when a person leaves the organisation entirely.

---

### Session: August 14, 2026

**Decision: trial expiry comparison uses datetime boundary, not ISO string comparison (August 14, 2026)**
Raised by: All protected routes returning 403 after workspace select in dev environment.
Root cause: core_dependencies.py compared `datetime.now(timezone.utc).isoformat()` (e.g. "2026-08-14T10:30:00.123456+00:00") against `date.isoformat()` (e.g. "2026-08-14") as plain strings. Since the left string is longer and shares the prefix, it is always greater from midnight UTC on the expiry day. Trials lost their final full day.
Chosen: Parse trial_expires_at with date.fromisoformat(trial_expires_at[:10]), construct midnight UTC of that date, add timedelta(days=1) to get the end-of-day boundary. Compare datetime.now(timezone.utc) >= boundary.
Why: Proper datetime objects are the correct tool for datetime comparison. The slice [:10] future-proofs against token variants that may carry a full datetime string rather than a date-only string.

**Decision: single /expired page with plan-aware copy, not two separate pages (August 14, 2026)**
Raised by: Need to handle both TrialExpiredError and PlanExpiredError with appropriate UI.
Chosen: One /expired route, one PlanExpired.tsx component. Reads plan from JWT claims (plan === "TRIAL" vs plan === "EXPIRED") to switch headline and body copy. CTA and sign-out are identical in both cases.
Why: The gate behaviour is identical. Two pages means two interceptor targets, two route registrations, and two components that are 90% the same. Single page is simpler to maintain. Copy branching is two ternary expressions.

**Decision: 403 interceptor matches exact error strings, non-expiry 403s fall through (August 14, 2026)**
Raised by: Need to distinguish expiry 403s (redirect to /expired) from permission 403s (surface as normal error).
Chosen: Interceptor checks error.response.data.error against the exact strings "Your trial has expired." and "This workspace has expired. Please renew to continue." before the generic backendMessage handler. If neither matches, falls through. Window.location guard prevents redirect loop.
Why: String matching on known error messages is precise and doesn't require a backend code field addition. The two expiry messages are stable constants defined in exception classes. Permission denied messages are different strings and fall through correctly.

**Decision: trial warning banner at 7 days (amber) and 2 days (red), per-session dismiss (August 14, 2026)**
Raised by: Product requirement confirmed by Ceekay.
Chosen: TrialBanner mounted in PageShell. trialDaysRemaining computed from claims.trial_expires_at. 7 >= days > 2: amber banner with renewal CTA. 2 >= days > 0: red banner with explanation of what expiry means (workspace pauses, data preserved, access suspended until plan activated). Dismiss state is useState(false), per-session only.
Why: 7 days is half the trial duration and gives meaningful lead time. 2 days triggers urgency and adds the consequence explanation so users are not surprised. Per-session dismiss is appropriate because the window is so narrow. Per-day persistence would be annoying for a 2-day warning.

**Decision: FeedbackWidget uses useReducer, not multiple useState calls (August 14, 2026)**
Raised by: ESLint rule flagging synchronous setState calls inside useEffect as cascading renders.
Chosen: Single useReducer with OPEN action resets all widget state (isOpen, rating, hovered, comment, submitting, submitted) in one dispatch. useEffect dispatches OPEN once. All interaction handlers dispatch typed actions.
Why: useReducer is the React-recommended pattern when multiple state variables change together. One dispatch is one re-render. Eliminates the cascading render warning and is semantically cleaner: the full open/close/submit state machine is expressed as explicit typed actions rather than scattered setState calls.

**Decision: feedback submit errors are always non-blocking (August 14, 2026)**
Raised by: API failure during feedback submit should not block the thanks state.
Chosen: apiPost call wrapped in try/catch with empty comment. stampCooldown and dispatch SUBMITTED always fire after the catch block, regardless of API outcome.
Why: Feedback submission is a best-effort telemetry action, not a transactional operation. A network error should never result in the user seeing an error state on a widget they voluntarily opened. The thanks state is the correct terminal state regardless of delivery outcome.

**Decision: permission gating is render-time filtering, not DOM manipulation (August 14, 2026)**
Raised by: GAS uses applyRoleGating_() to toggle display:none after render. v2 needed an equivalent.
Chosen: Two approaches working in tandem. (1) Sidebar: visibleNav computed by filtering NAV array against live claims at render time. Unauthorized items are never in the DOM. (2) Route guards: RequirePermission and RequireModule components in App.tsx redirect to / immediately if claims do not satisfy the check. Direct URL navigation is blocked, not just hidden.
Why: The GAS approach causes a flash of ungated content because the DOM manipulation fires after render. React renders synchronously from JWT claims that are available at mount time, so there is no flash. Route guards add a second layer the GAS could not provide: typing /settings in the URL bar redirects an Analyst even if they somehow had the URL.

**Decision: Audit Log gated to manage_settings (Owner-only by default) (August 14, 2026)**
Raised by: GAS does not gate the Audit Log. v2 needed a decision on access.
Chosen: /audit route wrapped with RequirePermission(manage_settings). manage_settings is Owner-only and not workspace-configurable (hardcoded in _role_permissions()). Audit Log is not visible in the sidebar for Managers or Analysts by default.
Why: The Audit Log exposes every write action in the workspace by every user. This is sensitive operational data appropriate only for the workspace Owner. The GAS did not gate it because GAS permissions were less mature. manage_settings is the closest existing key to an admin-level check.

**Decision: ReportBuilder output buttons disabled with tooltip, not hidden (August 14, 2026)**
Raised by: print_reports gates Download PDF and Send by Email. Whether to hide or disable them.
Chosen: Disabled with title="Requires Manager or Owner role" rather than hidden. The report builder is a numbered step flow (step 3 = output). Hiding step 3 entirely would be confusing.
Why: Hiding an element in a numbered sequence breaks the step communication. The user needs to understand that step 3 exists but is not available to them, and why. Disabled with a tooltip achieves this. All other gated buttons (Add Risk, Add Incident, etc.) are hidden because they are toolbar actions without step numbering.

**Decision: feedback trigger wiring deferred to next session (August 14, 2026)**
Raised by: Feedback widget system complete but triggers not yet wired into individual components.
Chosen: Documented here, deferred to next session. Trigger call: useFeedbackStore.getState().trigger(event, label) inside success handler (not during render). Use .getState() not the hook selector since it is called imperatively inside async callbacks.
Trigger sites:
- add_risk / "How was adding your first risk?" -> AddRiskModal on submit success
- import_risk / "How was the import experience?" -> ImportModal on import success
- print_pdf / "How was the report generation?" -> PrintModal on generate success
- ai_insights / "How were the AI insights?" -> AIModal on AI run complete
- ai_dashboard / "How was the AI dashboard summary?" -> dashboard AI summary on complete
- log_incident / "How was logging your first incident?" -> Incidents add handler on success
- invite_user / "How was the invite experience?" -> Users InviteModal on success

---

### Session 15: August 14, 2026 — Logo, Module Enforcement, Feedback Triggers, Module Gating

**Decision: product logo URL is the sole brand image used across all pages and emails (August 14, 2026)**
Raised by: Login page and all auth pages used a placeholder SVG icon. Email header had no image. Favicon pointed to a non-existent /favicon.svg.
Confirmed URL: https://smartrisksheets.com/wp-content/uploads/2025/09/cropped-Smartrisksheets-favicon-v2.png. Source: App.html line 6, Github_index.html line 7, Unified_code.gs line 457.
Chosen: This URL used in frontend/index.html (favicon), app/services/email.py _ext_header() (email header image), and all 8 auth/onboarding page brand icons replacing placeholder SVGs. Sizes: 40x40 on auth-shell pages (Login, Register, ForgotPassword, ResetPassword), 36x36 on picker and expired pages (WorkspacePicker, CreateWorkspace, AcceptInvite, PlanExpired).
Why: Single URL confirmed from three independent GAS reference files. Centralised as _PRODUCT_LOGO constant in email.py so it is defined once for all email templates.
**Decision: Supabase Auth dropped in favour of self-managed bcrypt passwords (August 15, 2026)**
Raised by: Supabase Auth created a structural CI gap (login tests required live Supabase), split user identity across two systems (auth.users + accounts), and ran two JWT systems simultaneously with only one actually used for session management.
Chosen: password_hash TEXT column added to accounts (migration 029). bcrypt via direct import handles hashing and verification. hash_password and verify_password added to core/security.py. login() and register() in services/auth.py rewritten to use local bcrypt. accept_invite() in services/invite.py sets password_hash directly instead of calling Supabase admin.create_user. supabase_uid column retained in schema but no longer written to. Supabase Storage (logo uploads) unaffected.
Why: Pre-launch with no real users is the correct moment to make this change. The codebase already had bcrypt imported. Self-managed auth eliminates the Supabase Auth dependency, makes CI fully hermetic, simplifies the invite flow, and removes the identity split entirely.

**Decision: password reset implemented with 15-minute JWT tokens via Resend (August 15, 2026)**
Raised by: ForgotPassword.tsx and ResetPassword.tsx used supabase.auth.resetPasswordForEmail and supabase.auth.updateUser. Both broken after Supabase Auth removal.
Chosen: create_reset_token() in core/security.py generates a JWT with type=reset and 15-minute expiry. POST /auth/forgot-password generates the token and sends it via send_reset_email() in services/email.py using Resend. POST /auth/reset-password validates the token and updates password_hash. token_version is incremented on reset to invalidate all existing sessions. Frontend reads ?token= query param from URL instead of Supabase auth state change event.
Why: Consistent with the existing invite token pattern (same JWT secret, same jose library). No new DB columns needed. 15-minute expiry is tighter than the previous 60-minute Supabase default and appropriate for a security-sensitive action.

**Decision: asyncpg statement_cache_size=0 for Supabase transaction pooler (August 15, 2026)**
Raised by: OSError Network unreachable on Render with direct Supabase connection (IPv6 vs IPv4). Switched to transaction pooler. Pooler uses pgbouncer which does not persist prepared statements between connections, causing InvalidSQLStatementNameError.
Chosen: statement_cache_size=0 in connect_args on the SQLAlchemy async engine. Forces asyncpg to use simple queries instead of prepared statements.
Why: Transaction pooler is the correct connection method for a hosted backend on Render. The statement cache is an optimisation that only works with persistent connections. Disabling it has negligible performance impact at current scale.

**Decision: Vercel SPA routing via vercel.json (August 15, 2026)**
Raised by: Direct URL navigation to /login and other routes returned 404 because Vercel was looking for static files at those paths.
Chosen: frontend/vercel.json with a single catch-all rewrite rule routing all paths to /index.html.
Why: Standard requirement for any React SPA deployed to Vercel without Next.js.

**Decision: CI test suite uses Alembic migrations not create_all() (August 15, 2026)**
Raised by: SQLAlchemy create_all() failed with asyncpg on Windows because the Tenant model uses server_default="ARRAY['risk']" which asyncpg rejects inside CREATE TABLE DDL.
Chosen: setup_db fixture runs alembic upgrade head in a subprocess with os.environ.copy() so the test DATABASE_URL overrides .env. Teardown drops and recreates the public schema.
Why: Alembic uses raw op.execute() SQL which asyncpg handles correctly. Also guarantees the test schema is always identical to production migrations, not an ORM approximation.

**Decision: auth-brand-icon and picker-brand-icon divs removed when replacing with product logo img (August 14, 2026)**

Raised by: The CSS classes applied a teal background behind the placeholder SVG. The product logo image has its own background and would render incorrectly over a teal layer.
Chosen: The wrapping div is removed entirely. The img tag uses inline style for borderRadius and flexShrink only. These are one-off values on a single element and meet the inline style exception rule in the setup document.
Why: Keeping the div would double-background the image. Two simple inline values are cleaner than a new CSS class for a single element across 8 pages.

**Decision: require_module() follows the require_permission() pattern exactly (August 14, 2026)**
Raised by: Backend routes were accessible to any authenticated user regardless of workspace module configuration.
Chosen: require_module(module) returns an async dependency that calls get_active_tenant and checks module in claims["modules"]. Returns claims dict. For read-only routes that previously used get_active_tenant, require_module replaces it directly. For mutation routes that already use require_permission, require_module is added as a side-effect dep (_: dict = Depends(require_module(...))). FastAPI deduplicates get_active_tenant since it is the same function object.
Why: Identical pattern to require_permission means no new concepts. Side-effect dep on mutation routes preserves the existing claims variable name and avoids renaming parameters. Deduplication is a FastAPI guarantee, not a runtime risk.

**Decision: ai_dashboard feedback trigger skipped permanently (August 14, 2026)**
Raised by: 7 trigger sites documented in previous session. ai_dashboard listed as dashboard AI summary on complete.
Root cause: V2 dashboard Executive Intelligence section (UnifiedSection and RiskSection) is statically computed from data already fetched by useDashboard. There is no user-triggered AI call, no button, and no async action to attach the trigger to. GAS had a similar computed section. Neither version has an on-demand AI generate action on the dashboard.
Chosen: Trigger skipped. Not deferred. No dashboard AI generate button will be added to accommodate the trigger.
Why: Adding a UI element whose sole purpose is to satisfy a telemetry trigger inverts the product design. The feedback system captures reactions to deliberate user actions. Viewing a computed section is not an action worth instrumenting.

**Decision: LookupEditorContent receives visibleKeys as prop, saves all LOOKUP_KEYS regardless (August 14, 2026)**
Raised by: incident_category and incident_severity must be hidden for risk-only workspaces without wiping their DB values on save.
Chosen: visibleKeys prop controls which keys render in the chip editor. handleSave and isDirty still iterate full LOOKUP_KEYS. Hidden keys remain in state initialised from lookups on mount, so their values are unchanged and the save patch sends them back as-is.
Why: The alternative (filtering LOOKUP_KEYS in handleSave) would send an incomplete patch and potentially blank incident keys for risk-only workspaces that later upgrade to unified. Sending all keys on every save is idempotent and safe.

**Decision: Google Analytics confirmed absent from GAS version (August 14, 2026)**
Raised by: Ceekay mentioned GA was possibly added to the GAS version.
Finding: Searched every .gs and .html file in the project for gtag, G-, UA-, googletagmanager, analytics.js. Zero results. GA was not added to the GAS version.
Chosen: GA4 will be added fresh to V2. Pending: user to provide GA4 Measurement ID (G-XXXXXXXXXX). Implementation: add gtag script block to frontend/index.html. No backend changes required. Both are destructive in different ways and must be visually distinct but consistently guarded. The WorkspaceMember row deletion leaves the Account intact so the person retains any other workspace access they have.

---

### Session: August 13, 2026 — Report Builder PDF Alignment, Preview Editability, Activity Feed Fix

**Decision: PDF cover page redesigned to match GAS Puppeteer-rendered HTML (August 13, 2026)**
Raised by: Side-by-side comparison of V2 PDF and GAS PDF. V2 cover was minimal with no left border, no serif title, inline metadata, no disclaimer.
Chosen: ReportLab cover page rebuilt with navy 5pt left border via LINEBEFORE on wrapper Table. Times-Bold 26pt title (closest ReportLab serif to GAS Georgia). Eyebrow text "RISK MANAGEMENT REPORT" in 8pt bold navy. Stacked metadata grid with small-caps labels (Prepared For, Date Prepared, Distribution, Report Reference). Disclaimer paragraph. Navy footer bar with org name and ref value. Confidentiality chip as bordered Table with teal dot (&#9679;) using Paragraph XML font tags.
Why: GAS uses Puppeteer (HTML to PDF). ReportLab cannot replicate CSS natively. Translation targets the visual intent of each GAS element using the closest ReportLab primitive. Navy LINEBEFORE on a wrapper Table is the ReportLab equivalent of CSS border-left.

**Decision: two-pass canvas class used for Page X of N footer (August 13, 2026)**
Raised by: GAS PDF shows "Page 1 of 8" on every page. V2 showed "Page 1" only.
Chosen: _make_canvas_cls factory returns a Canvas subclass that overrides showPage (snapshots state) and save (replays all states with total page count). Footer is drawn in save, not in _on_page. doc.build(story, canvasmaker=canvas_cls) activates two-pass rendering.
Why: ReportLab's BaseDocTemplate does not know total page count during first pass. The two-pass canvas subclass is the standard ReportLab pattern for this. _on_page handles only the header bar. Footer ownership moved entirely to the canvas class to avoid double-drawing.

**Decision: LINEAFTER corrected to LINEBEFORE throughout AI callout and rec cards (August 13, 2026)**
Raised by: All teal left borders were appearing on the right side of callout boxes.
Root cause: LINEAFTER in a single-column Table draws the right edge of the cell. LINEBEFORE draws the left edge. GAS uses CSS border-left which maps to LINEBEFORE in ReportLab.
Chosen: All LINEAFTER replaced with LINEBEFORE in _ai_callout and _render_rec_card.
Why: One-line fix per occurrence. No structural change needed.

**Decision: _render_residual_risk_trend uses line chart, exposure trend uses bar chart (August 13, 2026)**
Raised by: GAS uses svgLine_() for residual risk trend and svgBar_() for exposure trend. V2 used bar chart for both.
Chosen: New _render_line_chart function added translating svgLine_(). PolyLine for the line, Polygon for area fill at alpha=0.12, Circle dots, String labels. _render_residual_risk_trend and _render_incident_analytics route through it. Exposure trend and incident trend remain bar charts.
Why: Residual risk trend is a continuous metric (average score over time) — a line chart shows the trajectory. Exposure index is a discrete monthly snapshot — a bar chart is appropriate. GAS made this distinction explicitly.

**Decision: donut chart added to Risk Distribution PDF block (August 13, 2026)**
Raised by: GAS PDF shows a donut chart with legend on the left and BY CATEGORY table on the right. V2 showed two plain tables.
Chosen: _make_donut_drawing function added using ReportLab Wedge shapes. Outer radius 20mm, inner hole radius 11mm. Single-slice case splits into two 180-degree wedges (ReportLab degenerates on a 360-degree Wedge). Center total text and inline legend embedded in the Drawing. Level table replaced with the Drawing in the left column.
Why: ReportLab does not render SVG natively. Manual Wedge-based donut is the correct translation of GAS svgDonut_(). The Drawing approach integrates cleanly into Platypus flowable layout.

**Decision: all residuals rounded to whole numbers in report service (August 13, 2026)**
Raised by: GAS uses Math.round(r.residual) throughout. V2 used round(..., 1) producing one decimal place. Top risks residuals were raw floats from the database (e.g. 10.08, 11.52).
Chosen: round(..., 1) changed to round() in compute_risk_snapshot, compute_residual_risk_trend, compute_findings, compute_risk_ownership. r.residual wrapped in round() in compute_top_risks and compute_top_emerging_risks.
Why: GRC reports are executive documents. Decimal residual scores add noise without precision value since the inputs (likelihood × impact) are integers. Whole number residuals match GAS behavior and are cleaner to read.

**Decision: all AI-generated text in Report Preview made editable via NarrativeTA (August 13, 2026)**
Raised by: After running Generate AI Narrative, all AI callout boxes became read-only divs. Users could not correct or refine the AI output before exporting.
Chosen: AICallout component deleted. All AI block components (AIExecSummary, ExecutiveCommentary, TopRisksTable, MajorIncidentsTable, RecommendationsBlock, ExecutiveDashboardBlock) now render NarrativeTA pre-filled with AI text. Edits call onEdit(blockKey, value) which writes to aiData[blockKey]. aiData is passed to build_pdf as ai_data on export so edits flow to the PDF.
Why: The GAS preview uses textareas for all narrative content including AI output. Users must be able to refine AI text for their specific context. Making AI output non-editable contradicts the purpose of a preview panel.

**Decision: non-AI block narrative edits flow to PDF via ai_text override (August 13, 2026)**
Raised by: Editing NarrativeTA for blocks like risk-snapshot updated aiData[blockKey] but the PDF renderer ignored it, always using data.get("narrative") from blockData.
Chosen: All non-AI block renderers where _ai parameter was previously unused now use ai_text or data.get("narrative"). Parameter renamed from _ai to ai_text on all affected functions.
Why: The NarrativeTA edit path already correctly writes to aiData. The PDF builder already passes ai_data[key] as ai_text to every renderer. The only gap was the renderers discarding it. Renaming _ai to ai_text and adding the or fallback is the minimal correct fix with no API or data model changes.

**Decision: ActivityFeed insight float precision fixed with two-decimal rounding (August 13, 2026)**
Raised by: Score change insight showed "improvement of 2.6399999999999997 points" due to IEEE 754 float subtraction.
Chosen: rise = Math.round(Math.abs(n - o) * 100) / 100. fmt helper formats whole numbers as integers, others as .toFixed(2). Applied to o, n, and rise in the template string.

---

## Session: August 14, 2026 — Phase 16 QA fixes, Risk Register feature completions

**Decision: last_login never stamped on login (August 14, 2026)**
Raised by: Users page Last Login column showed dash for all users. Column existed on Account model and was returned by the route but was never written.
Chosen: In services/auth.py login(), after the account is confirmed to exist and before tokens are built, set account.last_login = datetime.now(timezone.utc), db.add(account), await db.flush(). Runs on every successful login regardless of workspace count or PIN flow.
Why: The fix must be inside login() so it applies to all login paths. Placing it after the account fetch and before any branching ensures every authenticated login records the timestamp.
New imports: datetime, timezone added to the existing from datetime import timedelta line in services/auth.py.

**Decision: source column added to risks table to track external-origin risks (August 14, 2026)**
Raised by: Every risk row showed a hardcoded "Internal" badge. Risks approved from external submissions had no distinguishing marker.
Chosen: Migration 028 adds source VARCHAR NOT NULL DEFAULT 'internal' to the risks table. models/risk.py gains source = Column(String, nullable=False, server_default='internal'). RiskCreate gains source: str | None = None. RiskResponse gains source: str = 'internal'. services/risk.py create_risk() maps source=payload.source or 'internal' into the Risk() constructor. services/external.py approve_submission() passes source='external' in the RiskCreate payload for risk-type submissions. types/risk.ts Risk interface gains source: string. RiskTable source badge is now data-driven: teal background and teal text for 'external', existing blue for 'internal'.
Why: The source origin must be set at creation time in the approval flow. Storing it on the Risk row means no join is needed at query time and the information survives long after the ExternalSubmission record is archived.

**Decision: AI modal target redesign, confidence dropdown removed (August 14, 2026)**
Raised by: AI modal only offered New Risks and All Risks. No way to run AI on the currently filtered view or on individually selected risks. Confidence dropdown in the modal was redundant with the workspace ai_confidence setting in AI and Automation settings.
Chosen: Three UI targets: New Risks (maps to backend target 'empty'), Filtered Risks (resolves all matching IDs via listRisks with current filter params and page_size 1000, sends as target 'selected' with risk_ids), Selected Risks (uses checked checkbox IDs, disabled when nothing checked). Confidence dropdown removed from modal entirely. Backend schemas/risk.py AIInsightRequest confidence changed from str = 'balanced' to str | None = None. Validator updated to allow None and skip validation in that case. Backend service already does payload.confidence or ai_cfg['confidence'] so None correctly falls through to workspace setting. Frontend AIInsightRequest type removes confidence field. Existing frontend-backend confidence mismatch ('aggressive' in type vs 'assertive' in schema) resolved by removal.
Why: Centralising confidence in the workspace AI settings is more consistent with the GRC model where settings are configured by the workspace owner and applied uniformly. Per-run overrides added complexity without clear user value. The filtered and selected targets use the same backend 'selected' path with resolved risk_ids to avoid any backend schema change.

**Decision: Risk register multi-select checkboxes (August 14, 2026)**
Raised by: No way to select individual risks for targeted AI insight generation.
Chosen: selectedIds: Set<string> state in RiskRegister. handleToggle adds/removes a single ID. handleToggleAll toggles all IDs on the current page (adds if any unchecked, removes all if all checked). Both wrapped in useCallback. RiskTable gains selectedIds, onToggle, onToggleAll props. Checkbox column added as the first column with a select-all header checkbox. Clicking the checkbox cell stops propagation so the row detail modal does not open. Selection persists across page navigation so users can check risks on multiple pages before running AI.
Why: Set<string> is the correct structure for ID membership checks. useCallback with risks dependency ensures handleToggleAll always references the current page. Propagation stop is required to preserve the existing row-click-to-detail UX.

**Decision: bell button pending count badge (August 14, 2026)**
Raised by: Bell icon in the Risk Register toolbar showed no indication of pending external submissions. Users had no way to know submissions were waiting without clicking through.
Chosen: usePendingCount() hook already existed and returns count from GET /api/v1/external/pending/count. Imported in RiskRegister, pendingCount derived as data?.count ?? 0. .notif-count CSS class added to index.css: absolute positioned, top -5px right -5px, teal background, white text, 16px height, pill shape. Badge rendered inside the bell button when pendingCount > 0.
Why: The endpoint and hook were already built in Phase 9. This is pure wiring. The notif-count class is modelled after gs-pulse but is a labelled count rather than a dot.

**Decision: AI insight table column empty after generation, root cause and fix (August 14, 2026)**
Raised by: AI modal showed correct updated count but risks table ai_insight column remained empty after closing the modal.
Root cause: handleGenerateAI called setRefreshKey(k => k + 1) which schedules a useEffect re-fetch asynchronously. The re-fetch fires after the current render cycle. By the time the user closed the modal, the fetch may not have completed or the risks state may not have settled. The risks data was written to the DB correctly but the in-memory state was stale when the user saw the table.
Chosen: await fetchRisks({ ...currentFilterParams, page, page_size: PAGE_SIZE }) explicitly inside handleGenerateAI after generateAI resolves, before returning the result to the modal. setRefreshKey is kept alongside to trigger the stats re-fetch. Because handleGenerateAI awaits fetchRisks, the risks state is updated with fresh data before the modal shows the success screen. When the user closes the modal, the table already reflects the AI insights.
Why: Relying on useEffect indirection introduced a timing gap. Awaiting the fetch directly in the handler makes the refresh deterministic and synchronous within the async flow.

**Decision: AI row flash after generation (August 14, 2026)**
Raised by: No visual feedback on which rows were updated after AI generation, unlike the teal flash applied to newly added or edited risks.
Chosen: New aiFlashIds: Set<string> state in RiskRegister. After fetchRisks completes in handleGenerateAI, aiFlashIds is set to new Set(r.updated_ids) then cleared with setTimeout after 2400ms, matching the add/edit flash duration. RiskTable gains aiFlashIds?: Set<string> prop (optional for backwards compatibility). Row className ORs flashId === r.id and aiFlashIds?.has(r.id) against the same row-flash class. Flash only fires when r.updated_ids.length > 0.
Why: The updated_ids array is already in AIInsightResult. Reusing the existing row-flash CSS class means no new animation or CSS is needed. Optional prop keeps the component backwards-compatible.

**Decision: global font-weight base correction (August 21, 2026)**
Raised by: V2 UI appeared thicker and heavier than V1 across all text, table cells, and inputs.
Root cause: `body`, `button/input/select/textarea`, and `table/th/td` all had `font-weight: 600` globally in index.css. GAS V1 sets no global font-weight, defaulting to browser 400.
Chosen: Drop all three selectors to `font-weight: 400`. All component-specific weights (700 on .btn, 900 on thead th, 800 on .card-title) remain and continue to override upward.
Why: The blanket 600 base was the single cause of the heavy appearance. No component changes needed.

**Decision: im-card hover lift with :has() flicker suppression (August 21, 2026)**
Raised by: Adding translateY(-4px) lift to im-card:hover caused flickering on cards with interactive children. The card lifts 4px, the cursor exits the child element hit area, hover deactivates, card drops, cursor re-enters, loop repeats.
Chosen: `.im-card:has(.af-feed-row):hover, .im-card:has(.ap-plan-link):hover { transform: none; box-shadow: var(--shadow); }`. Cards with interactive clickable content do not lift. All other im-cards keep the full hover animation.
Why: :has() is self-maintaining, requires no JSX class changes, and is supported in all modern browsers as of 2023.

**Decision: gauge mount sweep animation (August 21, 2026)**
Raised by: Risk Distribution bar chart has Recharts built-in entry animation. Risk Health gauge had no equivalent.
Chosen: `useState(0)` for animatedFill, `useEffect` with 50ms setTimeout sets animatedFill to real fillLen. Existing CSS transition on strokeDasharray plays the sweep. Extended to 0.8s ease-out.
Why: 50ms delay is required to allow the browser to paint the initial empty arc before the transition fires. Without it the browser batches the update with the initial render and the animation does not play.

**Decision: health status neutral class for Monitoring badge (August 21, 2026)**
Raised by: Monitoring badge (51-75 range) returned empty string from healthStatusCls so .sr-delta rendered with no background or color, appearing as plain dark text.
Chosen: healthStatusCls returns 'neutral' for 51-75. `.sr-delta.neutral { background: #f8fafc; color: #94a3b8; }` matching V1 base .sr-delta gray pill style.
Why: Named class is cleaner than relying on base class fallback. Matches V1 exactly.

**Decision: control signal scale conversion, two locations (August 21, 2026)**
Raised by: Control Strength always displayed as single-digit value and never reached the 50 or 70 thresholds.
Root cause: control_effectiveness column stores 1-5 integers. Both services_risk.py (stat card) and services_dashboard.py (dashboard KPI) passed raw values directly as percentages.
Chosen: Multiply by 20 in both locations. `avg_eff = round((sum(eff_vals) / len(eff_vals)) * 20)` in services_risk.py. `round(float(risk_row.avg_ctrl or 0) * 20, 1)` in services_dashboard.py.
Why: 5 * 20 = 100 is the correct ceiling. 1 * 20 = 20 is the correct floor. No cap needed.

**Decision: MatrixSettings preset highlight persistence (August 21, 2026)**
Raised by: Switching to ISSCL preset and saving works but navigating away and returning resets the highlight to SmartRisk default.
Root cause: activePreset initialises to 'smartrisk' as hardcoded useState default. On remount local state resets regardless of saved config. Init block populated form but never updated activePreset.
Chosen: detectPreset(data) iterates PRESETS entries and returns the matching preset name if every key matches, otherwise 'custom'. Called on query.data init and on handleReset.
Why: Comparing saved values against preset values is the only reliable source of truth.

**Decision: Executive Insights AI rewrite architecture (August 21, 2026)**
Raised by: Engineering brief (executive-insights-dev-brief.pdf). Current static RiskNarrative produced unsupported claims with no data backing. Brief specifies 4-sentence, 50-word, fact-only summary.
Chosen: New GET /api/v1/dashboard/exec-insights endpoint. Backend derives all input fields from existing dashboard data via get_dashboard(), no new DB queries except for distinct owners list. Calls claude-haiku-4-5 with exact system prompt from brief. Returns JSON with summary HTML, action items, word count, and owners list. Frontend uses TanStack Query with 30-min staleTime.
Exposure reduction deduplication: activity feed entries deduplicated by risk_id before counting to mitigate OI feed duplicate-entry bug.
['exec-insights'] added to useRisks invalidate() so any risk mutation triggers regeneration.
Action plan modal: xl size (860px), owner dropdown per item (local state only, not persisted), Export as PDF via window.open + print(), white header matching other modals, ap-horizon-tag color corrected from #7fe8cf to #01b88e for white background visibility.
Why: Single AI call returning JSON covers summary and action plan in one round trip. Haiku is sufficient for structured factual output. 30-min staleTime balances freshness with cost. Lazy load keeps main dashboard latency unaffected.

**Decision: duplicate POST /risks/ai route causing AIInsightRequest AttributeError (August 22, 2026)**
Raised by: AttributeError: 'AIInsightRequest' object has no attribute 'rows' on the AI insight endpoint.
Root cause: Two handlers were registered for POST /risks/ai. FastAPI matched the first, which passed AIInsightRequest into risk_service.bulk_import(). That function immediately accessed payload.rows, which does not exist on AIInsightRequest.
Chosen: Removed the first (stale) handler entirely. The second handler calls ai_risk_service.generate_insights with the correct permission (generate_ai) and rate limiter. request: Request param retained for slowapi.
Why: The first handler was a stale copy left during a refactor. Removing it restores correct routing with no behaviour change to the surviving handler.

**Decision: dashboard DeltaBadge signal arrows reintroduced (August 22, 2026)**
Raised by: Signal arrows (▲/▼) missing from DeltaBadge in IncidentSection and UnifiedSection. RiskSection health delta already had arrows inline.
Chosen: DeltaBadge updated in both files to render ▲ +X% / ▼ X% using Math.abs to prevent double sign on negatives. Optional period prop added for native title tooltip on hover, matching GAS sr-dtip data-tipText pattern. period derived from snapshot_delta.has_data and snapshot_delta.period_label at component level.
Why: DeltaBadge is a local helper in each file. The change is isolated and does not affect any other component.

**Decision: 30-Day Action Plan owner persistence via identity pattern (August 22, 2026)**
Raised by: Assigned owners reset to blank every time the modal was closed and reopened because state lived inside ActionPlanModal which unmounts on close.
Chosen: assignedOwners state lifted to ExecInsightCard where it survives the modal lifecycle. State stored as { summary: string, owners: Record<number, string> } rather than a plain Record. During render, assignedOwners resolves to saved owners only if ownersState.summary matches data.summary. On mismatch (new AI cycle) it resolves to {} automatically. setOwner stamps the current data.summary at assignment time so the match persists.
Why: useEffect(() => reset, [data]) was the naive alternative but React flags it as a cascading-renders anti-pattern. The identity pattern achieves the same reset behaviour during render with no extra effect and no extra cycle.

**Decision: PDF report parity pass approach — systematic GAS HTML to ReportLab translation (August 22, 2026)**
Raised by: PDF output from services_pdf_report.py diverged from GAS Reportservice.gs across cover page, all block renderers, font sizes, padding, colors, and level badge styles.
Chosen: Section-by-section comparison of raw GAS HTML output (including CSS class definitions) against ReportLab code. Each disparity recorded in a table before any patch is written. Changes applied as surgical find/replace per section. Shared helpers (_kpi_table, _ai_callout, _S["body"], _level_badge_cell) fixed once and cascade to all call sites.
Notable decisions within the pass:
- _S["body"] color corrected from #0f172a to #333333 matching GAS global td/p color rule.
- _kpi_val_paragraph value font corrected from 18pt to 15pt (GAS 20px × 0.75).
- _ai_callout padding corrected from 8pt to 12pt/14pt matching GAS .ai-callout { padding: 12px 14px }.
- executive-dashboard posture row: GRID removed, value font 20pt → 13pt, padding 4px → 12px.
- _level_badge_cell added as a shared helper matching GAS levelBadge_gs_() pill badge spec exactly.
- key-risk-movements has-data branch fully implemented (was a stub returning empty).
- Commentary section icons corrected: Impact ▲ (△ U+25B3), Recommended Focus ✓ (U+2713).
Why: Systematic comparison before coding prevents compounding errors. Shared helper fixes are preferable to per-site fixes because they cascade correctly and are maintained in one place.

**Decision: matrix-aware risk distribution donut (August 22, 2026)**
Raised by: Risk distribution donut hardcoded ORDER = ["Low", "Medium", "High", "Very High"] and LEVEL_COLORS keyed by label string. Any workspace with custom matrix labels (e.g., "Moderate") gets an empty donut and wrong colors.
Chosen: Three-layer fix. (1) MatrixConfig fetched in build_context and stored on ReportContext. (2) compute_risk_distribution reads band labels from ctx.matrix_config and includes them as band_labels in the payload. (3) _make_donut_drawing replaced LEVEL_COLORS string-keyed dict with _BAND_COLORS_BY_POS list (green → amber → red → dark red → very dark red by position). Slices built as (label, count, color_hex) tuples keyed by ORDER index. ORDER read from data.get("band_labels") with fallback.
Why: Level colors must be positional (band 1 = green regardless of label) not nominal (label == "Low" = green). Any string-keyed approach breaks for custom labels. Position-based assignment is the only correct approach for a label-agnostic system.

**Decision: global font-weight base correction (August 21, 2026)**
Raised by: V2 UI appeared thicker and heavier than V1 across all text, table cells, and inputs.
Root cause: `body`, `button/input/select/textarea`, and `table/th/td` all had `font-weight: 600` globally in index.css. GAS V1 sets no global font-weight, defaulting to browser 400.
Chosen: Drop all three selectors to `font-weight: 400`. All component-specific weights (700 on .btn, 900 on thead th, 800 on .card-title) remain and continue to override upward.
Why: The blanket 600 base was the single cause of the heavy appearance. No component changes needed.

**Decision: im-card hover lift with :has() flicker suppression (August 21, 2026)**
Raised by: Adding translateY(-4px) lift to im-card:hover caused flickering on cards with interactive children. The card lifts 4px, the cursor exits the child element hit area, hover deactivates, card drops, cursor re-enters, loop repeats.
Chosen: `.im-card:has(.af-feed-row):hover, .im-card:has(.ap-plan-link):hover { transform: none; box-shadow: var(--shadow); }`. Cards with interactive clickable content do not lift. All other im-cards keep the full hover animation.
Why: :has() is self-maintaining, requires no JSX class changes, and is supported in all modern browsers as of 2023.

**Decision: gauge mount sweep animation (August 21, 2026)**
Raised by: Risk Distribution bar chart has Recharts built-in entry animation. Risk Health gauge had no equivalent.
Chosen: `useState(0)` for animatedFill, `useEffect` with 50ms setTimeout sets animatedFill to real fillLen. Existing CSS transition on strokeDasharray plays the sweep. Extended to 0.8s ease-out.
Why: 50ms delay is required to allow the browser to paint the initial empty arc before the transition fires. Without it the browser batches the update with the initial render and the animation does not play.

**Decision: health status neutral class for Monitoring badge (August 21, 2026)**
Raised by: Monitoring badge (51-75 range) returned empty string from healthStatusCls so .sr-delta rendered with no background or color, appearing as plain dark text.
Chosen: healthStatusCls returns 'neutral' for 51-75. `.sr-delta.neutral { background: #f8fafc; color: #94a3b8; }` matching V1 base .sr-delta gray pill style.
Why: Named class is cleaner than relying on base class fallback. Matches V1 exactly.

**Decision: control signal scale conversion, two locations (August 21, 2026)**
Raised by: Control Strength always displayed as single-digit value and never reached the 50 or 70 thresholds.
Root cause: control_effectiveness column stores 1-5 integers. Both services_risk.py (stat card) and services_dashboard.py (dashboard KPI) passed raw values directly as percentages.
Chosen: Multiply by 20 in both locations. `avg_eff = round((sum(eff_vals) / len(eff_vals)) * 20)` in services_risk.py. `round(float(risk_row.avg_ctrl or 0) * 20, 1)` in services_dashboard.py.
Why: 5 * 20 = 100 is the correct ceiling. 1 * 20 = 20 is the correct floor. No cap needed.

**Decision: MatrixSettings preset highlight persistence (August 21, 2026)**
Raised by: Switching to ISSCL preset and saving works but navigating away and returning resets the highlight to SmartRisk default.
Root cause: activePreset initialises to 'smartrisk' as hardcoded useState default. On remount local state resets regardless of saved config. Init block populated form but never updated activePreset.
Chosen: detectPreset(data) iterates PRESETS entries and returns the matching preset name if every key matches, otherwise 'custom'. Called on query.data init and on handleReset.
Why: Comparing saved values against preset values is the only reliable source of truth.

**Decision: Executive Insights AI rewrite architecture (August 21, 2026)**
Raised by: Engineering brief (executive-insights-dev-brief.pdf). Current static RiskNarrative produced unsupported claims with no data backing. Brief specifies 4-sentence, 50-word, fact-only summary.
Chosen: New GET /api/v1/dashboard/exec-insights endpoint. Backend derives all input fields from existing dashboard data via get_dashboard(), no new DB queries except for distinct owners list. Calls claude-haiku-4-5 with exact system prompt from brief. Returns JSON with summary HTML, action items, word count, and owners list. Frontend uses TanStack Query with 30-min staleTime.
Exposure reduction deduplication: activity feed entries deduplicated by risk_id before counting to mitigate OI feed duplicate-entry bug.
['exec-insights'] added to useRisks invalidate() so any risk mutation triggers regeneration.
Action plan modal: xl size (860px), owner dropdown per item (local state only, not persisted), Export as PDF via window.open + print(), white header matching other modals, ap-horizon-tag color corrected from #7fe8cf to #01b88e for white background visibility.
Why: Single AI call returning JSON covers summary and action plan in one round trip. Haiku is sufficient for structured factual output. 30-min staleTime balances freshness with cost. Lazy load keeps main dashboard latency unaffected.

**Decision: print CSV scope resolution and page_size cap alignment (August 14, 2026)**
Raised by: CSV export from Print modal only exported the current page (PAGE_SIZE = 5 risks) instead of the full register. Two root causes: scope 'filtered' used the in-memory risks array (current page only); scope 'all' API call used page_size 9999 which exceeded the backend le=200 constraint and returned 422, causing silent fallback to the current page.
Chosen: Backend routes/risks.py page_size cap raised from le=200 to le=1000, matching the workspace risk limit enforced by the quota system. Frontend page_size changed from 9999 to 1000 in both handlePrint and handleGenerateAI. Both 'all' and 'filtered' scopes in handlePrint now call listRisks with page_size 1000, spreading current filter params for 'filtered' and passing no filters for 'all'. The in-memory risks array is never used as a CSV source. If the API call fails, a toast error fires and the function returns early instead of silently falling back to partial data.
Why: 1000 is the correct semantic ceiling because the quota system enforces a hard limit of 1000 risks per workspace. No workspace can have more than 1000 risks, so page_size 1000 guarantees a complete result in one call.

**Decision: label-agnostic report compute functions (August 22, 2026)**
Raised by: Audit of services_report.py revealed six locations where band label strings ("Medium", "Low", "High or Critical") were hardcoded. Any workspace using custom matrix labels (e.g., "Moderate", "Extreme") received incorrect counts (zero) or misleading narrative text.
Chosen: Four-part fix. (1) compute_risk_snapshot counts by level_index (== 1 for low, == 2 for mid) instead of by_level string lookup. Band label names read from ctx.matrix_config.band_1_label and band_2_label for narrative. (2) compute_top_risks and compute_top_emerging_risks now include level_index in the returned risk dict for PDF consumption. (3) compute_risk_distribution narrative reads band labels from matrix_config before string assembly; mc block moved above narrative to make labels available. (4) compute_executive_dashboard bullet rephrased to "elevated risk bands" — label-agnostic by design since the elevated group can span multiple bands.
Why: Any approach that matches level names as strings is fragile against workspace customisation. level_index is the authoritative positional signal; band label strings are display-only. All logic that branches on level must use the index, never the string.

**Decision: position-based PDF level colors (August 22, 2026)**
Raised by: _level_badge_cell and _level_color in services_pdf_report.py used string matching ("critical", "very high", "high", "medium"). Custom labels such as "Extreme" or "Moderate" fell through to the green (low) fallback, producing incorrect badge colors in generated PDFs.
Chosen: Both functions accept an optional level_index: int | None = None parameter. When supplied, color is read from _BAND_COLORS_BY_POS[level_index - 1] (a position-keyed list, not a label-keyed dict). Added parallel _BAND_BG_COLORS_BY_POS for badge background tints. String-match fallback retained for callers where level_index is unavailable (incident severity in _render_major_incidents has no matrix index and correctly stays string-matched). _mov_section call site passes r.get("previous_level_index") ready for when risk history schema stores it; code path is currently unreachable (has_data: False always).
Why: Same principle as the compute layer — positional assignment is the only correct approach for a label-agnostic system. String matching is a display convenience, not a reliable branch condition.

**Decision: AI confidence setting wired to Anthropic temperature (August 22, 2026)**
Raised by: ai_confidence workspace setting (values: conservative, balanced, assertive) was fetched by get_ai_config and returned as the confidence key, but services_ai_report.py used a hardcoded _TEMPERATURE = 0.5 on every call. The workspace setting had no effect.
Chosen: _TEMPERATURE removed. _CONFIDENCE_TEMPERATURE dict maps conservative → 0.3, balanced → 0.5, assertive → 0.7. _call() accepts temperature: float = 0.5 and passes it to the Anthropic messages.create call. generate_report_narrative resolves temperature via _CONFIDENCE_TEMPERATURE.get(ai_cfg['confidence'], 0.5).
Why: The three-value range (0.3, 0.5, 0.7) maps directly to the intent of the GAS option labels without producing erratic output at extremes. The default 0.5 fallback ensures safe behaviour if an unknown value appears in the JSONB.

**Decision: AI sub-policy fields wired through to report prompts (August 22, 2026)**
Raised by: ai_policy_industry, ai_policy_tone, ai_policy_sensitivity, ai_policy_extra are stored in workspace JSONB and surfaced in the settings UI but get_ai_config only returned ai_policy. The four sub-policy fields were never available to services_ai_report.py.
Chosen: AIConfig TypedDict extended with policy_industry, policy_tone, policy_sensitivity, policy_extra. get_ai_config fetches all four with empty-string defaults. generate_report_narrative assembles a combined policy string from all non-empty fields in order, with labelled prefixes for industry/tone/sensitivity ("Industry context:", "Tone:", "Sensitivity:"). Combined policy appended to system prompt as before. auto_run confirmed correctly consumed in routes_risks.py for risk creation; not a report pipeline concern, no change made.
Why: All four fields exist in the schema and settings UI for a reason. Omitting them from the prompt assembly silently discards workspace customisation that the user has explicitly configured.

**Decision: trial workspace tooltip approach — inline reveal instead of floating bubble (August 22, 2026)**
Raised by: Trial users needed feedback explaining why "Switch workspace" and "+ Add workspace" are disabled. Native title attribute does not fire on pointer-events: none buttons. Floating CSS ::after tooltip clipped by overflow: hidden on .topbar-dropdown and pushed off viewport at the right edge.
Chosen: Two-variant CSS approach. Base .tooltip-wrap uses bottom-positioned ::after for open contexts (workspace picker page, where there is vertical space). .tooltip-wrap--inline overrides ::after to position: static, rendering the tip text as an inline block directly below the disabled item inside the dropdown. overflow: hidden removed from .topbar-dropdown (6px padding makes it redundant; no visual side effect). Both variants use data-tip attribute on the wrapper span so the disabled button's pointer-events: none does not block hover detection.
Alternatives rejected: right-positioned floating tooltip went off screen (dropdown is at right edge). Left-positioned floating tooltip overlapped page content and appeared partially obscured. Native title attribute invisible on disabled elements.
Why: Inline reveal is reliable regardless of container overflow or viewport position. It matches the visual weight of a dropdown hint rather than a tooltip bubble, which is appropriate for a constrained dropdown context.

**Decision: Google OAuth implicit flow with userinfo verification, no google-auth package (August 23, 2026)**
Raised by: Google login required for both register and login pages. Backend needs to verify the Google token and find or create an account.
Chosen: Frontend uses @react-oauth/google useGoogleLogin with flow: 'implicit'. Callback provides access_token. Frontend POSTs access_token to /api/v1/auth/google. Backend calls Google userinfo endpoint (https://www.googleapis.com/oauth2/v3/userinfo) via httpx to verify token and retrieve email and name. No google-auth package added to requirements.
Alternatives rejected: ID token flow (GoogleLogin component) requires google-auth package for JWT verification. Auth code flow requires GOOGLE_CLIENT_ID secret on backend, adds complexity. httpx is already in requirements; using it for userinfo avoids any new dependency.
Why: httpx is already present. Userinfo endpoint verification is simpler than JWT signature verification and requires no new package. Implicit flow with a custom-styled button matches the product design without forcing Google's native button rendering.
Drawback recorded: Google Cloud Console OAuth client must have authorised JavaScript origins explicitly listed. Wildcard domains are not accepted. Dynamic Vercel preview URLs cannot be pre-authorised; staging uses a fixed Vercel alias (staging.smartrisksheets.com) instead.

**Decision: onboarding wizard as a single 6-step component with atomic submission (August 23, 2026)**
Raised by: The existing pages_CreateWorkspace.tsx was a single-page form (workspace name + industry dropdown only). Reference HTML designs showed a 6-step wizard with rail navigation, progress bar, and industry tiles.
Chosen: Single React component with internal step state (1-6). All wizard data held in a WizardData object in useState. Submitted atomically on Launch: POST /api/v1/workspaces, POST /api/v1/auth/select-workspace, PATCH /api/v1/lookups (categories, non-blocking), POST /api/v1/settings/logo + PATCH /api/v1/settings (logo, non-blocking), POST /api/v1/users per invite (fire-and-forget).
Alternatives rejected: Per-step persistence via separate API calls per step creates orphaned tenant records on drop-off and requires a token dance (workspace must exist to get tenant-scoped token, but token is needed for PATCH calls on subsequent steps). Multi-route wizard (separate URL per step) adds route configuration and URL-based state management with no user benefit for a linear 6-step flow completed in one sitting.
Why: Atomic submission is the correct approach when all data is collected in one sitting and there is no multi-day or resume use case. Failure is clean: single error, no partial records.

**Decision: wizard fields added as tenant columns, org_name stored in JSONB (August 23, 2026)**
Raised by: Wizard collects org_size, framework, timezone, date_format, org_name, currency. These needed to persist at workspace creation time.
Chosen: Migration 031 adds org_size, framework, timezone, date_format as proper VARCHAR columns on tenants. currency maps to the existing currency_symbol column. org_name goes into workspace_settings JSONB (no migration needed; that column already exists). Rationale for org_name in JSONB: it is display-only context, not a field that drives any backend logic. Framework, timezone, date_format are proper columns because they drive report formatting and settings queries.
Why: framework, timezone, date_format were already being stored in workspace_settings JSONB by the settings service. Promoting them to columns makes them queryable and removes dependence on JSONB parsing for fields with well-defined types. services_settings.py updated to read from columns with JSONB fallback for existing rows.

**Decision: risk categories wizard step appends to defaults, not replaces (August 23, 2026)**
Raised by: services_lookup.py seeds every new workspace with hardcoded category defaults (Strategic, Operational, Financial, Compliance, Reputational, Technical) via _merge_defaults. A PATCH from the wizard with only the user's chosen categories would silently replace all defaults with only those entries. A user who skips the step keeps the defaults; a user who engages loses them.
Chosen: Wizard launch handler fetches existing categories first (GET /api/v1/lookups), merges user choices using Set deduplication, then PATCHes the merged list. Skip leaves defaults untouched. User additions extend the defaults without overwriting them.
Alternatives rejected: Replacing entirely (Option B) produces a worse outcome for engaged users than for users who skip. Awareness-only with no persistence (Option C) makes the step feel pointless.
Why: Append preserves value in both paths: skip is safe, engagement is additive. The defaults are good starting points (they mirror the GAS LOOKUP_DEFAULTS). User additions are supplementary.

**Decision: report builder AI narrative step changed from Required to Optional (August 23, 2026)**
Raised by: step3Disabled was gated on rb.step < 3, meaning export (Download PDF, Send by Email) was blocked until AI narrative was generated. AI generation is a non-trivial operation and not all users need it for every export.
Chosen: step3Disabled changed to rb.step < 2. Export is available immediately after preview (step 2). AI narrative can still be generated at any point before export but is no longer a gate. Tag changed from Required to Optional. Preview toast updated to reflect the new flow.
Why: Blocking export on AI generation adds friction for users who want a clean PDF without narrative commentary, or who want to export quickly for an urgent meeting. The AI step remains visible and accessible; making it optional does not remove it.

**Decision: left accent border removed from trial warning and unsaved changes banners (August 23, 2026)**
[existing content unchanged]

**Decision: org_name JSONB key corrected from "org_name" to "organization" (August 28, 2026)**
Raised by: Wizard stored org_name under JSONB key "org_name" but services_settings.py _build_response reads _s("organization"). Key mismatch meant organization name was written to DB and silently lost, never appearing in Settings.
Chosen: routes_workspaces.py changed ws_settings["org_name"] to ws_settings["organization"]. No migration needed; workspace_settings is a JSONB column.
Why: Single character of key disagreement. Fix is surgical and non-breaking. No data migration needed for existing rows because JSONB reads fall back to empty string default for missing keys.

**Decision: TIMEZONES and FRAMEWORKS in wizard constants aligned to Settings dropdown values (August 28, 2026)**
Raised by: Wizard TIMEZONES used human-readable codes ("WAT (UTC+1)") while settings_WorkspaceSettings.tsx uses IANA identifiers ("Africa/Lagos") as option values. Wizard FRAMEWORKS had "NIST RMF" while Settings has "NIST CSF". Saved values never matched any Settings dropdown option, causing blank or wrong selections after onboarding.
Chosen: utils_constants.ts TIMEZONES replaced with IANA identifiers matching Settings exactly. FRAMEWORKS updated to match Settings option set (added NIST CSF, COBIT, ISO 27001; removed NIST RMF). INITIAL_DATA.timezone default changed from "WAT (UTC+1)" to "Africa/Lagos". Settings WorkspaceSettings INDUSTRIES list updated to include "Oil & gas" to match wizard tile key.
Why: A single source of truth for option values is mandatory. Wizard-saved values must resolve to valid select options in Settings or the form appears corrupted on first visit.

**Decision: WorkspacePicker fetches workspace list from API on mount (August 28, 2026)**
Raised by: WorkspacePicker read exclusively from authStore.workspaces (in-memory). After forced logout or token expiry during wizard, the store was empty even though DB had valid workspace_members rows. User saw empty picker with no way to access their workspace.
Chosen: WorkspacePicker useEffect fetches GET /api/v1/workspaces on mount, maps response to WorkspaceInfo[], calls setWorkspaces. Store data shown as fallback if fetch fails. routes_workspaces list endpoint updated to include member role in each workspace entry (required for WorkspaceInfo type).
Alternatives rejected: Reading only from store (current broken behavior). Relying on login to always populate the store (fails after forced re-login flow).
Why: The picker must reflect actual DB state at render time. API fetch on mount is the only reliable way to guarantee this.

**Decision: setWorkspaces called after wizard launch; queryClient cleared before navigation (August 28, 2026)**
Raised by: handleLaunch created the workspace and called setToken but never called setWorkspaces. Sidebar reads authStore.workspaces.find() which returned undefined for the new workspace, falling back to "SmartRisk". queryClient was not cleared before navigate("/"), meaning stale cache (settings, lookups) was served after navigation.
Chosen: After setToken, manually construct WorkspaceInfo with known values (role: "Owner", plan: "TRIAL", modules: ["risk"]) and call setWorkspaces. Call queryClient.clear() immediately before navigate("/").
Why: setWorkspaces is the only mechanism the sidebar uses to resolve workspace names. queryClient.clear() ensures all queries refetch fresh data scoped to the new workspace token on first load.

**Decision: refresh_access_token issues base token for accounts with no workspaces (August 28, 2026)**
Raised by: Users spending more than 15 minutes on the wizard had their access token expire. The refresh endpoint queried workspace_members for the account. New accounts with no workspaces returned empty rows, raised InvalidTokenError, returned 401. The interceptor then force-logged out the user, losing all wizard state.
Chosen: In refresh_access_token, when rows is empty, issue a fresh base token (same shape as login issues for no-workspace accounts) instead of raising. New refresh token also issued. Return both without a 401.
Alternatives rejected: Extending access token lifetime for all users (breaks the 15-minute security window for active sessions). Skipping refresh for no-workspace accounts (leaves the user with an expired token, same outcome).
Why: The no-workspace state is a legitimate application state during onboarding, not an error. The refresh must succeed so the wizard can complete workspace creation.

**Decision: Settings form dirty state fixed with key prop and post-save sync pattern (August 28, 2026)**
Raised by: WorkspaceSettings initialized form via useState from the settings prop. When query.data changed after mount (background refetch or mutation onSuccess updating cache), the prop updated but form did not. isDirty then fired the unsaved banner with no user interaction.
Chosen: WorkspaceSettings receives a key prop in pages_Settings.tsx tied to stable identity fields (name|organization|industry). Forces clean remount when data meaningfully changes. Additionally, all tab components (WorkspaceSettings, RolesTab, AITab, BriefTab, LookupEditorContent) sync their form state to the server response in their mutation onSuccess callbacks to prevent dirty state immediately after a successful save.
Alternatives rejected: useEffect to reset form on settings change (wipes mid-edit state on background refetch). Storing a baseline snapshot (adds state complexity).
Why: The key approach addresses the root cause (stale form from old prop). Post-save sync closes the secondary gap (form not matching normalized server response).

**Decision: Get Started drawer updated to remove wizard-covered steps, add matrix step (August 28, 2026)**
Raised by: Steps 7 (Brand your workspace) and 8 (Build your team) directly overlap with wizard Steps 1 and 6. Users arriving from the wizard would see these as unchecked even though they had just completed them. Risk matrix customization was deferred by the wizard but had no corresponding prompt in the drawer.
Chosen: Steps 7 and 8 removed. New step 3 added: "Customise your risk matrix" pointing to /settings. Step 2 description updated to acknowledge wizard-seeded categories. TOTAL_STEPS corrected from 8 to 7.
Why: The drawer should guide users through post-onboarding tasks, not repeat onboarding tasks. The matrix step closes the explicit deferral made in the wizard.

**Decision: auth left panels redesigned with auth-feature row pattern; legal footer added (August 28, 2026)**
Raised by: Design files (login.html, forgot-password.html, Create_Account_step1.html) provided updated left panel content. Current app used auth-info-card (glass cards with checkmark circles). Design used auth-feature rows (icon + title + subtitle). Each page had page-specific messaging rather than generic brand copy. Footer lacked legal registration information.
Chosen: New auth-feature, auth-features, auth-feature-icon, auth-feature-title, auth-feature-sub CSS classes added to index.css. All three pages updated with page-specific eyebrow, headline, description, and feature rows using Lucide icons (matching app brand, not Tabler icons from design). Legal footer added: NDPC/DCP/12625, ISO 31000 & COSO ERM, SmartRisk Sheets Technologies Limited, RC 9170218. auth-left h2 size increased from 26px to 34px to match design impact. No gradients added (brand rule maintained).
Alternatives rejected: Adopting Tabler icons (app uses Lucide throughout). Adding radial-gradient background (no gradients brand rule).
Why: Page-specific messaging improves conversion. Login says "Welcome back." Register says brand pitch. Forgot password says recovery-specific content. Legal footer is a compliance requirement.

**Decision: reset password token expiry confirmed as 15 minutes, not 24 hours (August 28, 2026)**
Raised by: Design HTML said "valid for 24 hours." The email body in send_reset_email said "15 minutes." create_reset_token uses timedelta(minutes=15). The left panel copy was initially written as "24 hours" matching the design, which was wrong.
Chosen: Left panel copy corrected to "15 minutes" to match the actual token expiry. Email body unchanged (already correct at 15 minutes). Token expiry unchanged.
Why: Copy must match the actual system behavior. Users who wait 24 hours before clicking a 15-minute link will receive an expired token error.

**Decision: send_reset_email wrapped in asyncio.run_in_executor (August 28, 2026)**
Raised by: send_reset_email calls resend.Emails.send() which is a synchronous blocking HTTP call. It was called directly inside the async forgot_password service, blocking the asyncio event loop for the duration of the Resend HTTP roundtrip.
Chosen: Wrapped in asyncio.get_event_loop().run_in_executor(None, send_reset_email, to, reset_link) to offload to a thread pool executor.
Why: Consistent with how other blocking calls are handled in the codebase. The email delivers identically; the event loop is no longer held.

**Decision: GoogleSignInButton network guard and pending state added (August 28, 2026)**
Raised by: When network is unavailable, clicking "Continue with Google" triggered the OAuth popup (or failed silently) with no feedback for up to 2 minutes. No loading state existed between button click and onSuccess firing.
Chosen: navigator.onLine checked before triggering login(). If offline, onError called immediately with network message. googlePending state added: true on click, false on onSuccess or onError. Button shows spinner and "Connecting to Google…" while pending. onError checks navigator.onLine at callback time to distinguish cancellation from network loss. Applied to both pages_Login.tsx and pages_Register.tsx.
Why: Users deserve immediate feedback. Two minutes of silent waiting is unacceptable UX. navigator.onLine is not 100% reliable but catches the most common case and costs nothing.

**Decision: Report Builder state persisted across navigation via Zustand store (August 28, 2026)**
Raised by: useReports state lived entirely inside the ReportBuilder page component. React Router unmounted the page on navigation. Every return visit reset canvas, settings, step, preview data, and AI narratives to defaults.
Chosen: New reportBuilderStore (Zustand, no persist middleware) holds activeBlocks, settings, step, blockData, aiData. useReports initializes useState from store on mount and writes back via set() whenever any of these fields change. reset() clears both store and local state atomically. "New report" button added to report builder header with confirm dialog before clearing. No localStorage used; state is session-level only (resets on page reload, which triggers loadSavedSettings from API as before).
Alternatives rejected: localStorage/sessionStorage (serialization complexity, size limits with blockData). Lifting useReports to app level (architectural change, affects all pages). CSS visibility (renders all pages simultaneously, wasteful).
Why: Zustand without persist is the lightest session-level persistence mechanism in the existing stack. Zero architectural change to the rest of the app. The reset button gives users explicit control over when to start fresh.

**Decision: PDF content width corrected from 170mm to 180mm to match GAS portrait margins (August 28, 2026)**
Raised by: GAS portrait CSS uses `@page{margin:18mm 15mm 22mm 15mm}`. Python used `margin = 20 * mm` giving 170mm content width. GAS content width = 210 - 15 - 15 = 180mm. The 10mm gap caused KPI label wrapping, narrower cells, and unnecessary vertical growth on the executive dashboard.
Chosen: `_make_doc` margin changed from 20mm to 15mm. All content page elements (HRFlowable at 100%, posture row, bullet rows, KPI table) inherit the wider frame automatically. Dashboard-specific hardcoded 170mm references updated to 180mm.
Why: Root cause fix rather than compensating with smaller fonts. Matches the actual GAS geometry.

**Decision: _kpi_table restructured as flat table; LINEBEFORE on first column only (August 28, 2026)**
Raised by: Previous implementation wrapped each KPI in a nested Table with its own LINEBEFORE, creating a colored vertical divider before every metric. GAS reference has a single colored left-edge accent on the strip, no inter-cell borders. The nested tables also doubled padding overhead (inner 10+6pt + outer 4pt = 20pt per cell dead space), causing label text to wrap.
Chosen: Flat multi-row Table where all KPI values share row 0 and all labels share row 1. LINEBEFORE applied to (0,0)-(0,-1) only (first column across all rows). First KPI color used for the single left accent. Padding tightened to 8pt left, 4pt right, 7pt top on value row, 6pt bottom on last row.
Alternatives rejected: Keeping nested tables but suppressing LINEBEFORE on all but the first — workable but still carries the double-padding problem. Complete redesign of the KPI component — ruled out by spec.
Why: Flat table eliminates nested padding overhead, resolves label wrapping, and produces the correct single-accent visual matching GAS.

**Decision: Control Strength KPI added via control_effectiveness field on RiskRow (August 28, 2026)**
Raised by: `compute_executive_dashboard` had only 5 KPIs. GAS computes 6 including Control Strength from `ctrlEffToNum_` / `_ctrlStrength`. `RiskRow` dataclass had no `control_effectiveness` field so the value was silently dropped in `_fetch_risks`.
Chosen: `control_effectiveness: int` added to `RiskRow`. `_fetch_risks` reads it from the ORM Risk model. `compute_executive_dashboard` computes `_ctrl_strength` as the average of non-zero values (assumes 0-100 scale, matching GAS default when lookup max = 100). Color thresholds: green ≥75, amber ≥50, red <50. Inserted fifth, between High Risks and Avg Residual.
Why: Data is already in the DB. The field just was not plumbed through the reporting layer. No migration required.

**Decision: _PillChip custom Flowable replaces rectangular Table chip on cover (August 28, 2026)**
Raised by: ReportLab Table does not support border-radius. The confidentiality chip was rendered as a Table with BOX border, producing a rectangle. GAS uses `border-radius:20px` producing a pill.
Chosen: `_PillChip(Flowable)` draws a rounded rect via `canvas.roundRect()` with radius = height/2 for a full pill shape. Placed in the same Table cell slot as the previous chip. `Flowable` added to platypus imports.
Alternatives rejected: Approximating with a small border-radius via ReportLab rounded corners (not available on Table). Using SVG (heavyweight, not needed).
Why: `canvas.roundRect()` is the correct ReportLab primitive for this geometry. Custom Flowable is the standard pattern when Tables cannot reproduce the required shape.

**Decision: Cover _meta_gap computed dynamically from frame height (August 28, 2026)**
Raised by: Cover used `Spacer(1, 6*mm)` before the metadata grid, leaving the metadata compressed into the top half of the cover. GAS uses `margin-top: auto` to push metadata toward the bottom.
Chosen: `_meta_gap = max(10*mm, frame_height - _top_est - _bot_est)`. Frame height = 297-18-14 = 265mm portrait. `_top_est` = 90mm (brand row + 48mm spacer + eyebrow + title + period + rule). `_bot_est` = 78mm (meta table + small spacer + disclaimer + footer bar), calibrated after a first render at 57mm overshot the target position by 16mm. Final gap = 97mm.
Why: Dynamic computation is preferred over an arbitrary large Spacer. The formula ties the gap to the actual frame height so it degrades gracefully for landscape or non-standard page sizes.

**Decision: PageTemplate sequencing fixed — NextPageTemplate before PageBreak (August 28, 2026)**
Raised by: `NextPageTemplate("content")` was placed after `PageBreak()` in the story. ReportLab allocates a new page's template at the point of the page break using the most recently processed `NextPageTemplate`. Placing it after meant the first content page used the cover template (`_on_cover_page`) and received no navy header.
Chosen: `NextPageTemplate("content")` moved immediately before `PageBreak()`. The trailing duplicate after the block pages comment removed.
Why: `NextPageTemplate` is a flowable that sets state for the next break. Its position relative to `PageBreak` in the story is what determines which template the new page receives.

**Decision: Report email wired to executive-dashboard block data; posture row and AI bullets added (August 28, 2026)**
Raised by: `_build_email_html` ignored `block_data["executive-dashboard"]` entirely, always using 4 hardcoded KPIs from individual blocks and a derived fallback for bullets. GAS prioritises `ed.bullets` from `computeExecutiveDashboard_`. AI-generated executive dashboard text was not passed to the email function at all. Org name was not shown in the email header.
Chosen: `_build_email_html` signature gains `ai_data` and `org_name`. KPIs sourced from `ed["kpis"]` (6 data-driven) when present, fallback to 4 hardcoded. Posture row (Status / Trend / Confidence) inserted when `ed["posture"]` is present. Bullet priority: AI text → `ed["bullets"]` → `_derive_bullets` fallback. `_esc()` added on all user-sourced strings. `send_report_email` gains `ai_data` and `org_name` parameters. Route passes `payload.ai_data` and `_org`.
Alternatives rejected: Keeping hardcoded KPIs (loses Control Strength and Avg Residual in email). Skipping posture row (useful executive context, data already present, one table row).
Why: Email should reflect the same data the PDF shows. Wiring the executive dashboard block closes the gap between the PDF and the email summary.

**Decision: RESEND_FROM_EMAIL updated to no-reply display name format (August 28, 2026)**
Raised by: Report emails were sent from bare `info@smartrisksheets.com` with no display name, making the sender unrecognisable and implying a monitored reply inbox.
Chosen: `RESEND_FROM_EMAIL=SmartRisk Pulse <noreply@smartrisksheets.com>`. Resend accepts RFC 5322 `Name <address>` format in the from field directly. Domain already verified. No code changes required.
Why: No-reply address sets correct expectations. Display name improves recognisability in recipient inboxes. Environment variable is the correct layer for this — the code passes the value through unchanged.
Raised by: Both banners had border-left: 4px solid applied alongside a 1px uniform border, creating an asymmetric visual extrusion on the left edge that conflicted with the card-style design language of the rest of the app.
Chosen: border-left removed from trial-warn--amber, trial-warn--red, and unsaved-banner. Uniform 1px border retained on all sides. Dark mode override for border-left-color on unsaved-banner also removed.
Alternatives considered: Top accent strip (border-top: 3px solid), icon-led no-border variant, compact pill. User decision to proceed with simple uniform border pending final design pass on the banner family.
Why: Uniform border is the least disruptive change and consistent with other card components in the app. The tinted background already provides sufficient visual signal for the warning state without a directional accent.
Raised by: Trial users needed feedback explaining why "Switch workspace" and "+ Add workspace" are disabled. Native title attribute does not fire on pointer-events: none buttons. Floating CSS ::after tooltip clipped by overflow: hidden on .topbar-dropdown and pushed off viewport at the right edge.
Chosen: Two-variant CSS approach. Base .tooltip-wrap uses bottom-positioned ::after for open contexts (workspace picker page, where there is vertical space). .tooltip-wrap--inline overrides ::after to position: static, rendering the tip text as an inline block directly below the disabled item inside the dropdown. overflow: hidden removed from .topbar-dropdown (6px padding makes it redundant; no visual side effect). Both variants use data-tip attribute on the wrapper span so the disabled button's pointer-events: none does not block hover detection.
Alternatives rejected: right-positioned floating tooltip went off screen (dropdown is at right edge). Left-positioned floating tooltip overlapped page content and appeared partially obscured. Native title attribute invisible on disabled elements.
Why: Inline reveal is reliable regardless of container overflow or viewport position. It matches the visual weight of a dropdown hint rather than a tooltip bubble, which is appropriate for a constrained dropdown context.

---

## Session: August 28, 2026 — Foundations Phase (Stream A and B Prerequisites)

**Decision: Residual risk formula corrected from percentage to scaled 1-5 (August 28, 2026)**
Raised by: User reported residual risk on the register table not visibly subtracting control effectiveness from inherent risk. Root cause: the August 17 decision changed `control_effectiveness` to a 1-5 integer scale but never updated the scoring formula. `_score()` still used `ce = value / 100`, giving a maximum reduction of 5% (severity=15, CE=5 → residual=14.25, rounds to 14). The stat card already converted 1-5 to percentage via `* 20`, confirming the 1-5 scale intent.
Chosen: `ce = (control_effectiveness or 0) / 5` in `app/services/risk.py _score()` and `src/utils/scoring.ts computeScore()`. Maps 1→20%, 2→40%, 3→60%, 4→80%, 5→100%. Standard formula `residual = severity × (1 - ce)` is unchanged. Verified against ISO 31000 / COSO ERM standard: residual = inherent × (1 - control effectiveness%). GAS used direct subtraction which is non-standard and breaks at low severity values.
Why: The stat card's `* 20` conversion was already treating 5 as 100% effective. The scoring formula had to match that interpretation. Direct subtraction (GAS pattern) is mathematically incorrect on a 1-25 severity scale.

**Decision: RiskUpdate.control_effectiveness le=100 corrected to le=5 (August 28, 2026)**
Raised by: The August 17 decision stated all three schemas carrying `control_effectiveness` were corrected to `le=5`. `RiskCreate` was fixed. `RiskUpdate` was missed and still had `le=100`. `BulkImportRow` was also missed and still had `le=100`.
Chosen: Both corrected to `le=5` in `app/schemas/risk.py`.
Why: A user editing an existing risk could submit CE=60, the formula would compute `ce=12.0`, and residual would go negative. The validator must enforce the same bounds as the form.

**Decision: Unevidenced control freshness state added as computed field (August 28, 2026)**
Raised by: Build brief for External Submission Link requires that promoted risks show no misleading residual when no control test has been logged. The existing `freshness` field tracks risk review recency from `last_reviewed_at`. A separate concept is needed for control test recency.
Chosen: `control_freshness` added to `RiskResponse` as a Pydantic v2 `@computed_field` derived from `control_last_tested`. Returns `'Unevidenced'` when `control_last_tested` is null, then `'Fresh'` / `'Aging'` / `'Stale'` using the same 15/30-day thresholds as `compute_freshness`. No DB column added — it is derived on every read. The residual cell badge in `RiskTable` switches from `r.freshness` to `r.control_freshness`. `RiskFreshness` type gains `'Unevidenced'`. `freshnessClass`, `freshnessColor`, `FRESH_META`, `.freshness-unevidenced`, and `.fresh-tip.unevidenced` all extended.
Alternatives rejected: Storing a separate `control_freshness` column (adds a migration and requires a write on every control_last_tested change). Modifying `compute_freshness` to use `control_last_tested` instead of `last_reviewed_at` (breaks existing freshness semantics for risk review tracking).
Why: The two freshness concepts are distinct: risk review recency (`freshness`, drives activity feed and phase-one tracking) and control test recency (`control_freshness`, drives residual credibility). Keeping them separate avoids conflating two independent governance clocks.

**Decision: Four new columns added to risks table for register enhancement (August 28, 2026)**
Raised by: Stream A Risk Register Enhancement requires Root Cause, Financial Exposure, Linked Decision, and Control Assertion Source fields on risks. These were not in the original schema.
Chosen: Migrations 032 and 033 add `root_cause TEXT`, `financial_exposure TEXT`, `linked_decision TEXT`, `control_assertion_source TEXT` to the `risks` table, all nullable, each in its own `op.execute()` call. All four added to `RiskCreate`, `RiskUpdate`, and `RiskResponse` schemas. `create_risk` constructor maps all four. `update_risk` handles them automatically via `model_dump(exclude_unset=True)`.
Why: All four are optional analyst-entered fields with no constraints or FK dependencies. TEXT nullable is the correct type. No existing query is affected.

**Decision: appetite_thresholds table created as a standalone service table (August 28, 2026)**
Raised by: Stream A adds an Appetite column to the risk register. Each risk must be compared against a per-category residual threshold set by the workspace. This data cannot live in `workspace_settings` JSONB because it is queried per-category on every register read and benefits from a typed indexed column.
Chosen: Migration 034 creates `appetite_thresholds` with `(tenant_id, category)` unique constraint, `threshold INTEGER` (1-25 scale matching severity), `rationale TEXT`, `set_by TEXT`, `set_at`, `updated_at`. Index on `tenant_id`. `AppetiteThreshold` ORM model and `AppetiteThresholdUpsert` / `AppetiteThresholdResponse` schemas created. Routes and frontend service deferred to Stream A.
Alternatives rejected: Storing thresholds in `workspace_settings` JSONB (non-queryable per category, requires full blob read and Python-side filter on every register load). Adding a `threshold` column to `lookups` (lookups stores label arrays, not per-category numeric values, mixing concerns).
Why: A standalone indexed table is the correct pattern for per-category numeric config that is read alongside every risk list query. Consistent with `matrix_config` pattern already established in this project.

**Decision: Two product streams scoped and sequenced (August 28, 2026)**
Raised by: Four uploaded files (risk register mock, appetite settings mock, submission form mock, build brief PDF) define two distinct build streams requiring sequencing.
Stream A: Risk Register Enhancement. Appetite thresholds settings tab, register table redesign (columns: Risk ID, Description, Owner, Business Impact, Severity, Level, Financial Exposure, Appetite, Decision Required), Decision Required tracking, Add/Edit modal updates (Root Cause, Financial Exposure, Control Assertion section with Last Tested and Assertion Source).
Stream B: External Submission Link. Tokenised public form, submission_tokens and risk_submissions tables, triage queue, scoring and promotion flow, five submitter notifications, rate limiting via DB counter table.
Chosen: Foundations first (this session), then Stream A, then Stream B.
Why: Stream A ships visible value to existing users with no new public attack surface. Stream B depends on Unevidenced state (now in foundations) and is the higher security surface. Scenario Mode deferred entirely: it belongs in a dedicated tab inside the risk detail view, not the Add/Edit modal, and requires a product decision on tier gating and storage model before building.
Why: Math.round(x * 100) / 100 eliminates 15-digit floating point noise at 2 decimal places. The fmt helper avoids trailing zeros (2.00 becomes 2). Both old and new scores formatted for consistency.

---

## Session: August 28, 2026 — Stream A: Risk Register Enhancement

**Decision: Appetite service uses select-then-upsert pattern, not INSERT ON CONFLICT (August 28, 2026)**
Raised by: The appetite PUT endpoint must insert if no record exists for the category, update if one does.
Chosen: Select first, branch on result: new record uses `db.add(row)`, existing record uses direct attribute assignment. `db.flush()` + `db.refresh(row)` follow in both branches. `# type: ignore[assignment]` on Column attribute writes per Pylance rules.
Alternatives rejected: `insert().on_conflict_do_update().returning()` — valid but more complex and harder to type safely under Pylance. Raw asyncpg upsert — bypasses ORM, breaks the project flush/refresh convention.
Why: Consistent with the pattern used in every other upsert in this codebase. Pylance-clean. No raw SQL.

**Decision: Appetite status uses 75% near-zone boundary (August 28, 2026)**
Raised by: The Appetite column needs a three-tier status (Within, Near, Exceeds) from residual vs category threshold.
Chosen: `exceeds` when `residual > threshold`; `near` when `residual > threshold * 0.75`; `within` otherwise. Validated against all four mock data points.
Alternatives rejected: Equal-to-threshold as "Within" — R-001 counterexample (residual=15, threshold=15 shows Near in mock). Fixed-point bands — fragile across the 1-25 scale.
Why: Percentage boundary adapts proportionally. The last 25% of a threshold triggers a caution state, matching standard GRC appetite governance logic.

**Decision: useEffect state reset replaced by key prop on RiskDetailModal mount (August 28, 2026)**
Raised by: `decisionText` state in `RiskDetailModal` needed resetting when a different risk was opened. Initial implementation used `useEffect(() => setDecisionText(''), [risk?.id])`, which React 19 flags as calling setState synchronously in an effect body.
Chosen: Remove the `useEffect` entirely. Apply `key={selected?.id ?? 'none'}` to the `RiskDetailModal` mount in `RiskRegister.tsx`. React remounts the component on key change, resetting all useState to initials automatically.
Alternatives rejected: `useEffect` with state setter — React 19 anti-pattern, cascading render warning. `useRef` to track previous id — adds complexity without correctness benefit.
Why: Idiomatic React identity-reset pattern. No effect needed. The detail modal remounts infrequently (only when selected risk changes), so there is no performance cost.

**Decision: undecided filter implemented as backend query param with separate count query (August 28, 2026)**
Raised by: The undecided button needs a workspace-wide count and must filter the risk list to undecided risks only.
Chosen: `undecided: bool | None = None` added to `list_risks` service and route. `Risk.linked_decision.is_(None)` applied when True. Frontend adds `undecided?: boolean` to `ListRisksParams`. A dedicated TanStack Query (`queryKey: ['risks', 'undecided-count']`, `page_size: 1`) reads `meta.total` for the button label independently of the main list query.
Alternatives rejected: Deriving count from current page risks — counts current page only, misleading when paginated. Dedicated `/risks/count` endpoint — extra route for no added capability since `list_risks` already returns total.
Why: Cheapest way to get a workspace-wide undecided count. TanStack Query caches and deduplicates independently. Auto-invalidated by any risk mutation since `['risks']` prefix matching covers `['risks', 'undecided-count']`.

**Decision: control effectiveness fields grouped into form-section card in RiskForm (August 28, 2026)**
Raised by: Three new control fields (Last Tested, Assertion Source) join existing Controls and Effectiveness fields. Four fields together need visual grouping to signal they form one governance unit.
Chosen: `.form-section` wrapper `gridColumn: span 12` inside the outer `.row`, containing a nested `.row` for the four control fields plus a `.form-section-note` explaining the governance clock relationship.
Alternatives rejected: Flat field layout alongside other form fields — no visual distinction in a long form. Section header as plain `<hr>` or text divider — insufficient affordance.
Why: Consistent with `.settings-section` pattern used throughout Settings. Signals to analysts that effectiveness, last tested, and assertion source are three aspects of one control quality assertion.

**Decision: Treatment filter UI removed from RiskRegister, state retained (August 28, 2026)**
Raised by: Treatment is no longer a table column. Keeping a filter for a column not visible in the table is confusing.
Chosen: Remove the Treatment `<select>` from the filter bar JSX. Retain `treatment` state, `setTreatment`, and all query param wiring.
Alternatives rejected: Full removal of all seven treatment references — correct long-term, deferred to avoid scope creep.
Why: The state always resolves to `undefined` in query params via `|| undefined`. No query is affected. The cleanup is a one-line find-replace on next RiskRegister touch.

---

## Session 21: September 8, 2026 — Admin Panel Architecture and Build

**Decision: Admin panel as separate static React app, not a protected route (September 8, 2026)**
Raised by: Admin panel scope discussion. Question was whether admin lives inside the main Pulse app or separately.
Chosen: Completely separate React app at admin.smartrisksheets.com. Admin routes on the existing FastAPI backend under /api/admin/, served by the same two Render services (staging and prod). Two new Render static site services added (admin staging, admin prod). No new backend service.
Alternatives rejected: Protected route inside main Pulse app (admin surface in same JS bundle as customer app, single JWT compromise = admin access). Separate Render backend service (unnecessary overhead, same codebase handles it).
Why: Admin and customer identity must never share the same attack surface. Separate deployment with separate auth chain eliminates the risk of a customer token being replayed against admin routes.

**Decision: Two admin roles, not three (September 8, 2026)**
Raised by: Initial proposal had super_admin, admin, and support. Team size is two people both needing full access.
Chosen: super_admin (full access including admin account management) and admin (everything except admin account management). Role stored in admin_accounts table. Enforced by get_current_admin and require_super_admin FastAPI dependencies.
Alternatives rejected: Three roles with support as read-only (unnecessary for current team size, adds complexity with no benefit). Single role (no ability to restrict a future third team member).
Why: Minimum viable RBAC for a two-person team. Extensible when a third person joins.

**Decision: Admin JWT uses separate ADMIN_JWT_SECRET env var (September 8, 2026)**
Raised by: Main app JWT_SECRET could be used for admin tokens since the algorithm is the same.
Chosen: ADMIN_JWT_SECRET is a required separate env var. Admin tokens carry type: "admin_access" claim checked on decode. A main app token signed with JWT_SECRET cannot be decoded by the admin dependency and vice versa.
Alternatives rejected: Shared JWT_SECRET with role claim check (single secret compromise gives admin access).
Why: Two independent secrets mean a compromised customer token cannot be replayed against admin routes under any circumstances.

**Decision: Admin token expiry set to 60 minutes (September 8, 2026)**
Raised by: Main app uses 15 minutes. Should admin be the same?
Chosen: ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES = 60. No refresh token for admin sessions.
Alternatives rejected: 15 minutes (too short for low-traffic internal tool, frequent re-auth is friction with no security gain at this scale).
Why: Admin panel is low-traffic, internally accessed, and not publicly reachable. 60-minute sessions are acceptable. No refresh token keeps the auth surface minimal.

**Decision: Error log middleware uses asyncio.create_task, not blocking DB write (September 8, 2026)**
Raised by: Pool analysis showed free tier Supabase is at risk of connection exhaustion if error log middleware holds connections during error bursts.
Chosen: The DB write in ErrorLogMiddleware is wrapped in asyncio.create_task(_persist()). Response returns to client immediately. Connection is acquired and released in background. Failed writes are silently swallowed inside _persist try/except.
Alternatives rejected: Blocking write (holds pool connection during every error, dangerous under burst conditions). Queue with worker (over-engineered for current scale).
Why: Fire-and-forget pattern completely removes the middleware from the request/response critical path. Pool pressure during an error storm is the worst time to add DB load.

**Decision: Pool size stays at pool_size=10, max_overflow=5 on Supabase free tier (September 8, 2026)**
Raised by: Dashboard uses 14 parallel sessions via asyncio.gather. Admin panel adds additional load. Pool total is 15.
Chosen: Keep pool unchanged on free tier. When upgraded to Supabase Pro, change pool_size to 20 and max_overflow to 10. No other changes needed.
Alternatives rejected: Batching dashboard parallel queries into two rounds of 7 (would double dashboard response time, unacceptable for the most latency-sensitive page).
Why: Dashboard parallel sessions were deliberately designed for speed. Serialising them defeats the design. The right fix is right-sizing the pool, not serialising queries. Deferred to Pro upgrade.

**Decision: Overview stats consolidated from 8 queries to 2 (September 8, 2026)**
Raised by: Initial service implementation used 8 separate await db.scalar() calls on one session, 8 round trips.
Chosen: Single SELECT with multiple COUNT(*) FILTER (WHERE ...) aggregates returns all workspace counters in one query. Second query counts distinct activated tenants from the risks table (separate table, cannot be joined without inflating counts). Total: 2 round trips.
Why: One DB round trip per logical question. Multiple scalar calls on one session is never acceptable when the same data can be returned in one aggregate query.

**Decision: Admin route files co-located in app/api/v1/routes/, not a separate app/api/admin/ folder (September 8, 2026)**
Raised by: ModuleNotFoundError on app.api.admin import. Folder did not exist.
Chosen: Admin route files live at app/api/v1/routes/admin_auth.py, admin_overview.py etc. Imported as app.api.v1.routes.admin_auth. Mounted under /api prefix (not /api/v1/) so full paths are /api/admin/*.
Alternatives rejected: Creating app/api/admin/ folder structure (requires __init__.py files, adds folder nesting with no architectural benefit).
Why: Matches the existing project structure. Zero new folders needed. Import paths are consistent with every other route file.

**Decision: Admin panel uses light theme matching Pulse, not dark (September 8, 2026)**
Raised by: Initial admin CSS used a dark navy theme. SmartRisk Sheets is a white-theme product family.
Chosen: Light theme tokens (--bg: #f6f8fa, --card: #ffffff, --surface: #f1f5f9, --text: #0f172a, --line: #e5e7eb). Sidebar stays navy #1F2854 as a fixed brand element, not a variable.
Alternatives rejected: Dark theme (inconsistent with product family identity, customer confusion risk).
Why: Brand consistency across products matters. The admin panel is still a SmartRisk product. The navy sidebar provides visual distinction between admin and customer context without a full dark theme.

**Decision: Sidebar text and border colours pinned to fixed rgba-white values (September 8, 2026)**
Raised by: Sidebar uses var(--text-secondary) and var(--muted) which resolve to dark values on light theme, invisible against navy sidebar background.
Chosen: All sidebar internal colours use fixed rgba(255,255,255,X) values and #01b88e for active state. Not CSS variables. Sidebar border uses rgba(255,255,255,0.10).
Why: The sidebar background is always navy regardless of theme. Its children must always be light-coloured. Using theme variables for sidebar text is a category error since the sidebar does not participate in the light/dark theme toggle.

**Decision: Admin app scaffolded with npm create vite, versions not hardcoded (September 8, 2026)**
Raised by: Package versions in package.json were written from training data (August 2025 cutoff) and could be stale as of September 2026.
Chosen: Use npm create vite@latest . -- --template react-ts to scaffold. Additional packages installed with npm install (npm resolves current stable versions). No hardcoded versions from Claude output.
Why: npm resolves current stable versions. Hardcoding versions from training data risks installing outdated packages with known vulnerabilities or breaking changes.

---

## Session 20: August 31, 2026 — Stream B: External Submission System + Infrastructure

**Decision: Tokenised public submission form, not workspace_id query param (August 31, 2026)**
Raised by: Phase 9 already built `/external/submit/risk?workspace_id=` which takes `workspace_id` from the request body. This is a security gap — any caller who knows a workspace UUID can submit.
Chosen: Stream B uses a token system. `submission_tokens` table stores a URL-safe 32-byte entropy token (via `secrets.token_urlsafe(32)`) per workspace. The public form URL is `/submit/{token}`. `workspace_id` is derived exclusively from the token record in the database. It is never accepted from the request body.
Alternatives rejected: Using workspace UUID as the URL param — guessable, enumerable. Using a short code — lower entropy, brute-forceable.
Why: A 32-byte URL-safe token has ~256 bits of entropy. It is not guessable, not enumerable, and scoped to one workspace. Even if leaked, it can be revoked without affecting existing submissions. Phase 9 endpoints remain untouched for backward compatibility.

**Decision: Rate limiting via DB counter table, not slowapi memory (August 31, 2026)**
Raised by: The public submission endpoint cannot use the existing slowapi limiter which uses in-process memory. Render cold starts reset memory, and multiple instances cannot share in-memory state.
Chosen: `rate_limit_counters` table with a single atomic `INSERT ON CONFLICT DO UPDATE` statement using a CASE expression to reset the window when expired. Two counters per submission: `ip:{ip}` (10/hour) and `token:{token}` (100/day). Atomic upsert runs in one round trip, no race condition.
Alternatives rejected: Redis/Upstash — new paid dependency. Slowapi with Redis backend — same dependency. Postgres advisory locks — more complex than an atomic upsert.
Why: The DB is already present, already connected, already survives restarts. The atomic upsert handles concurrent requests correctly without locks. Consistent with the project principle of not adding new infrastructure dependencies.

**Decision: Token revocation is permanent (soft-revoke only) (August 31, 2026)**
Raised by: Product decision needed on whether revoked tokens can be reactivated.
Chosen: Permanent soft-revoke. `revoked_at` timestamp is set and never cleared. No unrevoke endpoint exists. The revoke confirmation modal explicitly states this is permanent and that a new link must be created if collection needs to resume.
Why: Reactivation creates confusion about which submissions came in during the revoked window. Permanent revocation is cleaner operationally and easier to audit. Tokens are cheap to create.

**Decision: Triage queue and Token Manager accessed from Risk Register toolbar, not sidebar (August 31, 2026)**
Raised by: Initial design added both as sidebar nav items. After review, two extra sidebar items for a single-role admin function made the nav feel like a settings menu.
Chosen: Bell icon in Risk Register toolbar navigates to `/risks/triage` (Submissions Inbox). Link icon navigates to `/risks/submission-links` (Token Manager). Both pages have a back button to Risk Register. The routes remain protected (RequireModule risk + RequirePermission manage_risks). No sidebar entries.
Alternatives rejected: Sidebar entries with badge — adds clutter for all users including analysts who do not manage tokens. Modal instead of page — triage queue needs enough space for detail, combobox search, and action panels.
Why: The toolbar already had both icons with related functions (Phase 9). Stream B naturally evolves those icons into richer destinations. No new UI affordances needed. Sidebar stays clean.

**Decision: `promoted_risk_id` on risk_submissions typed as VARCHAR not UUID (August 31, 2026)**
Raised by: Runtime DBAPIError — asyncpg rejected `R-003` as input for a UUID column. Risk IDs in this project follow the pattern R-{year}-{sequence} or R-{number}, not UUID format.
Chosen: Migration 040 alters the column type from UUID to VARCHAR. `RiskSubmission` ORM model updated to `Column(String)`. `RiskSubmissionResponse` Pydantic schema updated to `str | None`.
Why: Risk IDs are human-readable strings, not UUIDs. The schema was written to mirror the risks table which uses a composite PK (id VARCHAR, tenant_id UUID), but `promoted_risk_id` references the string `id` not a UUID.

**Decision: Risk ID filter in list_risks changed to prefix ILIKE (August 31, 2026)**
Raised by: Merge combobox in triage queue enables searching by risk ID. Typing `R-` returned no results because the filter used exact match (`==`).
Chosen: `func.upper(Risk.id).like(f"{risk_id.strip().upper()}%")` replaces the exact match. This also improves the Risk Register's own ID filter bar — partial IDs now return matching results.
Alternatives rejected: Full-text search on ID — overkill. Client-side filtering — requires fetching all risks first.
Why: Prefix match is the natural behaviour for an ID search field. A user typing `R-0` expects to see `R-001`, `R-002`, `R-003`. Prefix ILIKE delivers this with a single indexed query.

**Decision: ensure_category auto-registers promoted categories to lookups (August 31, 2026)**
Raised by: When a submission is promoted with a category typed free-form in the promote panel, that category may not exist in the workspace lookups. The edit modal's category dropdown would not show the promoted category on next edit, and the appetite threshold would not match.
Chosen: `ensure_category(db, workspace_id, category)` added to lookup service. Called after `create_risk` in the promote service. Case-insensitive check prevents near-duplicates (e.g. "operational" vs "Operational"). Appends only if not already present.
Why: A promoted risk must remain fully editable. If the category is not in lookups, the edit modal cannot display it correctly and appetite matching fails. Auto-registration at promotion time is the correct single point of control.

**Decision: Appetite category matching made case-insensitive on frontend (August 31, 2026)**
Raised by: Appetite status showed "No threshold" for risks whose category string differed in casing from the appetite category string (e.g. risk has "operational", appetite has "Operational").
Chosen: `a.category.trim().toLowerCase() === (r.category ?? '').trim().toLowerCase()` replaces the exact `===` match in `RiskTable.tsx`.
Why: Case differences can enter the system via CSV import, promoted submissions, or legacy data. Case-insensitive matching is the correct behaviour for a category label comparison. The ensure_category function prevents future mismatches at the write level; this fix covers existing data.

**Decision: Triage reroute blocked at backend if incident module not enabled (August 31, 2026)**
Raised by: Risk-only workspaces do not have the incident module. The reroute outcome creates an incident. Allowing reroute on a risk-only workspace would write to the incidents table in violation of module gating.
Chosen: Route-level check: `if "incident" not in claims.get("modules", [])` raises HTTP 400 before the service is called. Frontend hides the button entirely when `!hasIncident` (reads from `useAuthStore`).
Why: Double guard — UI and backend. The UI guard prevents confusion (the button never appears). The backend guard is the security control. Module gating must be enforced at the boundary, not assumed from UI state.

**Decision: CORS multi-origin via comma-separated FRONTEND_URL (August 31, 2026)**
Raised by: Staging setup requires both `pulse.smartrisksheets.com` and `staging-pulse.smartrisksheets.com` to be allowed origins on the shared Render backend.
Chosen: `FRONTEND_URL` environment variable accepts a comma-separated string. `allowed_origins` property on Settings splits on commas and strips whitespace. `CORSMiddleware` receives `settings.allowed_origins` (a list) instead of `[settings.FRONTEND_URL]`.
Alternatives rejected: Two separate env vars — adds complexity. Wildcard CORS — unacceptable security posture for a production SaaS.
Why: Single env var, no code change needed when adding more origins. Works on Render without a redeploy beyond the env var change.

**Decision: Staging/production split using one shared backend (Option A) (August 31, 2026)**
Raised by: Team size is one tester. Full environment isolation (two Supabase projects, two Render services) is more setup than the team needs right now.
Chosen: One Supabase, one production Render service (deploys from main). A second Render staging service (deploys from staging branch) was also set up. Both frontends point at the same backend via shared env vars. Git workflow: all work on staging branch, Vercel auto-builds staging-pulse.smartrisksheets.com, tester reviews, PR to main triggers production deploy.
Staging domains: `staging-pulse.smartrisksheets.com` (not `staging.pulse` — Cloudflare could not resolve multi-dot subdomain).
Alternatives rejected: Option B (full environment isolation) — correct long term, overkill for one tester. Direct push to main — no QA gate before production.
Why: Lowest operational overhead for the current team size. The staging Render service gives the backend branch isolation without a second database. Can graduate to full isolation when the team grows.

**Decision: Register flow allows invited users to create their own workspace (August 31, 2026)**
Raised by: An invited user (whose email is already in accounts + workspace_members) received a DuplicateResourceError when attempting to register a new account to create their own workspace.
Chosen: Remove the hard block on `member_count > 0`. Instead, verify the password. If correct, return a login token with their existing workspaces. They land on the workspace picker where the Create Workspace button already exists. If incorrect, return InvalidCredentialsError. The workspace creation limit check counts `Tenant.created_by == account_id` (owned workspaces only), so invited memberships do not count against the limit.
Alternatives rejected: Keeping the DuplicateResourceError and adding a UI message — leaves the user with no path to create their own workspace. Creating a second account with a different email — incorrect, violates the one-account-per-email model.
Why: The distinction between owning a workspace and being a member of one is already correctly modelled via `Tenant.created_by` and `WorkspaceMember.role`. The registration flow needed to respect this distinction rather than conflating account existence with workspace ownership.

**Decision: Trial expiry banners include Request a Quote and Book a Custom Demo mailto CTAs (August 31, 2026)**
Raised by: Users seeing the trial expiry banner had no in-app path to act on it. The existing text only informed; it did not convert.
Chosen: Two pre-filled mailto links added to both the 7-day amber banner and the 2-day red banner in PageShell TrialBanner, and to the PlanExpired page. `MAILTO_QUOTE` and `MAILTO_DEMO` constants live in `src/utils/constants.ts`. Each mailto pre-fills subject and a structured body (organisation name, contact name, phone number fields). Clicking opens the user's default email client with the message ready to send to `info@smartrisksheets.com`.

**Decision: Refresh token carries active_tenant_id (September 1, 2026)**
Raised by: `refresh_access_token` took `rows[0]` from an unordered membership query because the refresh token carried no tenant. This silently moved multi-workspace users between tenants on every 15-minute refresh, and granted full workspace tokens to users still at the PIN gate or workspace picker.
Chosen: `create_refresh_token` accepts an optional `active_tenant_id`. Every call site that issues a token after the user has cleared the PIN gate or the workspace picker now passes it. `refresh_access_token` matches the stored tenant rather than guessing. Falls back to a base token when no tenant is established, routing the user to the picker.
Alternatives rejected: Letting the frontend post the desired tenant ID, which would allow a user sitting on the PIN screen to skip the gate by submitting `pending_tenant_id`.
Why: The refresh token is server-signed, so it is proof that the gate was passed, not a client claim. Only the server decides what goes into it.

**Decision: SameSite=None on refresh cookie (September 1, 2026)**
Raised by: Refresh cookie was `SameSite=Lax`. The refresh call is a cross-site XHR POST from Vercel (smartrisksheets.com) to Render (onrender.com). The browser withheld the cookie, the refresh failed, and users were force-logged out every 15 minutes.
Chosen: `SameSite=None; Secure`. `delete_cookie` on logout carries matching attributes.
Full fix: Map both Render services to subdomains under `smartrisksheets.com` so all requests are same-site and first-party. Safari and Brave block third-party cookies outright regardless of SameSite, so cross-site is not a viable permanent topology. Migration to custom domains pending.
Why: `None` is correct for both topologies (cross-site and same-site) so the cookie does not need to change again after the domain migration.

**Decision: _run in services_dashboard.py catches all exceptions and returns None (September 1, 2026)**
Raised by: A single `TypeError` in `_pct_delta` caused `asyncio.gather` to propagate the exception and return a 500 for the entire dashboard. One bad query in thirteen was taking down the whole page.
Chosen: `_run` wraps each query in try/except, logs the failing function name, and returns `None`. Empty fallbacks are applied at the `DashboardResponse` construction site. Sub-schemas already declare defaults on all fields, so the contract is unchanged and the frontend receives a fully shaped object.
Alternatives rejected: `asyncio.gather(return_exceptions=True)`, which pushes exception objects into the fourteen destructured variables and requires a null guard at every consumer.
Why: A failed dashboard card should render empty, not 500 the whole page. The tradeoff is that failures are silent to the user, so Render logs must be watched. `logger.exception` with the function name provides traceability.

**Decision: financial_exposure stays TEXT, display formatter prefixes currency symbol (September 1, 2026)**
Raised by: Item 11 requested the currency symbol to appear automatically in front of the financial exposure value. The column is TEXT, not NUMERIC.
Chosen: Display-only formatting via `formatExposure` in `src/utils/format.ts`. Prefixes the workspace currency symbol onto leading numeric portions only. Non-numeric values pass through unchanged.
Production data check: Three distinct values found: `251000` (plain figure), `100,000 per day` (figure with rate), `Unknown` (deliberate non-answer). Two of three carry information a NUMERIC column cannot hold.
Full fix deferred: A structured redesign with a numeric amount column plus a basis qualifier (one-off, per day, per month, per year, unknown) is the correct model. Deferred pending product decision on field shape and a backfill strategy for existing free-text values.
Why: Converting to NUMERIC would lose "100,000 per day" and "Unknown". The display formatter is a no-migration, no-data-loss improvement that answers the immediate complaint.

**Decision: Get Started steps rewritten to seven in setup order (September 1, 2026)**
Raised by: The existing steps did not include Risk Appetite (a Stream A feature), included Generate AI Insights (a feature tour rather than setup), and did not deep-link to specific Settings tabs.
Chosen: Seven steps in setup order: Dashboard, Risk Config, Risk Matrix, Risk Appetite, Add Risk, Import Risks, Executive Report. Settings steps link via `?tab=` query param. Settings page reads `?tab=` on mount and opens the matching tab. Progress storage key bumped to `gs_steps_v2_{tenantId}` to discard stale progress from old step ids.
Why: Risk Appetite must be set before the first risk is logged, or the appetite column reads "No threshold" indefinitely. The previous order asked users to add a risk before configuring anything.

**Decision: Supabase project separated into staging and production (September 1, 2026)**
Raised by: Both Render services shared one Supabase project, competing for 15 session-mode connections. The dashboard fan-out opens 13 concurrent connections per request. Any simultaneous load from prod and staging would exhaust the pool. More critically, staging test data was landing in production tables and staging migrations were altering the production schema.
Chosen: New Supabase project created for staging. Consolidated schema SQL script generated from migrations 001 to 040 with alembic_version stamp. Six environment values updated per environment: DATABASE_URL, SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_ANON_KEY on Render, VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY on Vercel.
Why: Correct long-term boundary. With each project on its own 15-connection pool, pool_size=10, max_overflow=5 is correctly sized and needs no change.

**Decision: Workspace logo orphan cleanup via Storage API, not direct SQL delete (September 1, 2026)**
Raised by: Supabase's `protect_delete()` trigger blocks direct DELETE on `storage.objects`. A SQL-based orphan sweep was not possible.
Chosen: One-off cleanup script and weekly scheduler job both call the Storage API DELETE endpoint, the same call used by `_delete_logo_from_storage`. One object at a time rather than bulk, to avoid guessing at the bulk endpoint's current request shape.
Root cause fixed: `routes_settings.py` never passed `old_logo_url` to `upload_logo`, so the delete branch in `services_settings.py` had never executed since launch.
Why: The lowest-friction conversion path from inside a SaaS trial is a pre-filled email. No new page, no form, no backend. The user clicks, reviews the pre-filled message, and sends.

**Decision: Workspace logo orphan cleanup via Storage API, not direct SQL delete (September 1, 2026)**
Raised by: Supabase's `protect_delete()` trigger blocks direct DELETE on `storage.objects`. A SQL-based orphan sweep was not possible.
Chosen: One-off cleanup script and weekly scheduler job both call the Storage API DELETE endpoint, the same call used by `_delete_logo_from_storage`. One object at a time rather than bulk, to avoid guessing at the bulk endpoint's current request shape.
Root cause fixed: `routes_settings.py` never passed `old_logo_url` to `upload_logo`, so the delete branch in `services_settings.py` had never executed since launch.

**Decision: Report register-state blocks use ctx.all_risks, change-tracking blocks retain date filter (September 4, 2026)**
Raised by: Imported risks with historical CSV dates were invisible in every report block. `_apply_date_filter_risks` correctly limits `ctx.risks` to the reporting window, but blocks like Top Risks, Snapshot, and Ownership ask "what is the current state of the register," not "what was logged in this period."
Chosen: Six register-state blocks switched to `ctx.all_risks`: `compute_exposure_index`, `compute_risk_snapshot`, `compute_top_risks`, `compute_risk_distribution`, `compute_findings`, `compute_risk_ownership`, `compute_recommendations`, `compute_executive_dashboard`. Change-tracking blocks (`compute_key_risk_changes`, `compute_top_emerging_risks`, trend slice loops) retain their existing date windows.
Alternatives rejected: Removing the date filter entirely would break period comparison blocks. Adding a `source` filter to exclude imported risks was rejected as the wrong product decision.
Why: A GRC report's top risks and ownership tables must reflect the full active register regardless of when each risk was entered. The date range controls "what changed in this period," not "what exists."

**Decision: PDF Top Risks table capped at 5 rows, backend returns 10 (September 4, 2026)**
Raised by: A 10-row table is too long for a board-level PDF cover section. User requested "top 3 or so."
Chosen: `[:5]` slice applied in `_render_risk_table` at PDF render time. Backend `compute_top_risks` still returns 10 so the AI prompt (which takes its own `[:5]`) and the preview (which renders all) are unaffected.
Why: The cap is a presentation decision, not a data decision. Keeping it at the render layer means the AI and preview remain consistent with the full dataset.

**Decision: Password reset link uses settings.allowed_origins[0], not settings.FRONTEND_URL (September 4, 2026)**
Raised by: `settings.FRONTEND_URL` is a comma-separated string when multiple frontend URLs are configured. Passing it raw to the reset link builder produced an invalid URL like `https://staging.example.com,https://app.example.com/reset-password?token=xxx`.
Chosen: `settings.allowed_origins[0]` which already splits, strips, and returns a clean list. Index 0 is the primary frontend origin.
Why: Minimal, correct, no new config needed.

**Decision: Logo proportional scaling in PDF via natural imageWidth/imageHeight (September 4, 2026)**
Raised by: Specifying both `width=44mm` and `height=22mm` in ReportLab `Image()` forces those exact pixel dimensions and distorts logos whose natural aspect ratio is not 2:1.
Chosen: Load `Image` without forced dimensions, read `imageWidth` and `imageHeight`, compute `scale = min(44mm / nw, 22mm / nh)`, apply to both axes. No PIL required.
Why: Proportional scaling is the correct default for logos. The bounding box (44x22mm) is a maximum, not a forced size.

**Decision: Cover body _top_est adjusted per logo presence to prevent blank page 2 (September 4, 2026)**
Raised by: The `_meta_gap` spacer calculation used `_top_est = 90mm` based on the brand text label (~6.4mm). The logo Image is 22mm tall, adding ~16mm to the top section and pushing total cover height ~16mm over the 265mm frame, causing the Table to split across two pages.
Chosen: `_top_est = 106 * mm if logo_bytes else 90 * mm`. Gap recalculates correctly for both states.

**Decision: Incident-only tier scrapped, trial defaults to full app (September 5, 2026)**
Raised by: Product decision to simplify from three tiers (risk-only, incident-only, unified) to two (risk-only, unified). Incident access is only available as part of unified. 14-day trial gives full unified access so users see the complete product before choosing a paid tier.
Chosen: `modules` ARRAY column controls tier access. No new plan string needed. Trial workspaces default to `['risk', 'incident']` via SQL update. On trial expiry, user selects risk-only (`['risk']`) or unified (`['risk', 'incident']`). Conversion managed from the admin panel (not yet built).
SQL to update existing workspaces: `UPDATE tenants SET modules = ARRAY['risk', 'incident'] WHERE modules = ARRAY['risk'];`. Must be run per environment before incident module is accessible to existing workspaces.
Why: The modules array already controls all route-level gating via `require_module`. No schema change needed. Incident-only had no production subscribers so no migration required.

**Decision: Severity level deletion requires reassignment, not hard block (September 5, 2026)**
Raised by: What happens to incidents referencing a severity level that is deleted?
Chosen: Reassignment at the point of deletion. `DELETE /api/v1/incident-severity/levels/{id}` returns 409 (DuplicateResourceError) with incident count if incidents reference the level and no `reassign_to` query param is provided. Frontend shows inline reassignment UI. User picks a replacement level. Service atomically updates all referencing incidents then deletes the level. If only one level remains, deletion is blocked with 422 (ValidationError). Cascade on `incident_sla_targets` and `incident_severity_risk_band_map` handles child rows automatically.
Why: A hard block is frustrating at scale. Reassignment is the pattern used by Stripe, Notion, and Linear for similar constraints. It gives the user agency while preserving data integrity. The FK to SLA targets cascades cleanly so no orphan rows are left.

**Decision: linked_risk_id stays TEXT with soft reference semantics (September 5, 2026)**
Raised by: Should linked_risk_id on incidents be a foreign key to the risks table?
Chosen: TEXT column, no FK. The risks table has a composite PK (id TEXT, tenant_id UUID). A FK with ON DELETE SET NULL on a composite reference would set tenant_id to NULL, violating its NOT NULL constraint. Service does a scoped lookup: `WHERE risks.id = linked_risk_id AND risks.tenant_id = tenant_id`. If the risk was deleted the lookup returns null and the UI shows a graceful fallback. The historical risk ID is preserved as a record.
Why: Same pattern as the existing linked_risk_id that was already on the incidents model before this session. A UUID surrogate key on risks would be the clean long-term solution but requires a migration and data backfill.

**Decision: SLA breach is a single shared function, compute_breach (September 5, 2026)**
Raised by: The PDF brief requires breach status to be computed from one place only. Dashboard KPI, settings live preview, and the escalation cron job must all agree on the same incident's breach status at all times.
Chosen: `compute_breach(age_hours: float, target_hours: float) -> bool` in `app/services/incident_severity.py`. This is the only location where breach logic lives. Called from: `get_stats` in `services_incident.py` (dashboard SLA breach KPI), `get_preview` in `services_incident_severity.py` (settings live preview), `job_incident_escalation` in `scheduler_jobs.py` (cron). No other function computes breach independently.
Why: The brief is explicit. Any divergence between the dashboard KPI and the settings preview produces user confusion and support requests.

**Decision: SLA targets store target_hours as normalized internal column (September 5, 2026)**
Raised by: The settings screen allows per-row unit selection (hours or days). The breach function must not branch on unit at query time.
Chosen: `incident_sla_targets` has three columns: `target_value NUMERIC` (display value), `target_unit TEXT` (hours or days, display unit), `target_hours NUMERIC` (normalized, written on save: hours if unit=hours, value * 24 if unit=days). The breach function reads `target_hours` only. The settings screen reads `target_value` and `target_unit` for display.
Why: Eliminates unit branching at every call site. Converting on write is one place. Reading is always the same column.

**Decision: Incident severity config is lazy-seeded on first GET (September 5, 2026)**
Raised by: New workspaces have no rows in incident_severity_levels. The settings tab would be empty on first open.
Chosen: `get_config` in `services_incident_severity.py` checks row count on entry. If zero, it calls `_seed_defaults` which inserts four levels (Very High 24h, High 72h, Medium 5d, Low 10d) with SLA targets, default escalation rules, and reference band map, then proceeds. No change to workspace creation route.
Why: Lazy seed is self-contained. It does not require touching workspace creation, which is already complex. Any workspace that opens the settings tab for the first time gets a working default.

**Decision: AddIncidentModal reset via unmount/remount, not useEffect (September 5, 2026)**
Raised by: Modal state needed to reset when the modal closes. A useEffect calling multiple setState on `[open]` was triggering React's cascading render warning.
Chosen: Remove the useEffect entirely. The component already has `if (!open) return null` which causes it to unmount on close and remount fresh on open. All useState initializers run from scratch on remount.
Why: React 19 pattern. useEffect calling synchronous setState inside the effect body is an anti-pattern when unmount/remount achieves the same result for free.

**Decision: null vs undefined in IncidentCreate/IncidentUpdate optional fields (September 5, 2026)**
Raised by: TypeScript errors when assigning null to fields typed as `?: string` (string | undefined).
Chosen: Fields typed `?: string | null` (linked_risk_id, linked_control, control_outcome, impact_confidence) accept both null and undefined. Fields typed `?: string` (financial_impact, incident_dt) accept only undefined. When clearing these fields in save patches, use `|| undefined`, not `|| null`. The distinction is preserved in the type definitions.
Why: `?: string` is shorthand for `string | undefined`. Passing null to it is a TypeScript error. Fields that may legitimately hold null as a meaningful value (cleared linkage) must be explicitly typed `?: string | null`.

**Decision: Risk.title does not exist on the Risk TypeScript type (September 5, 2026)**
Raised by: TypeScript error ts(2339) when referencing `r.title` in the AddIncidentModal risk dropdown.
Chosen: Use `r.description?.slice(0, 60) ?? ''` for the display text in the risk option. The Risk entity uses `description` as its primary text field. `title` is a field on Incident, not Risk.
Why: The Risk type was confirmed by reading types_risk.ts. No title field exists. Do not reference r.title on Risk objects in any component.

**Decision: Admin/Founder panel V2 deferred to its own phase (September 5, 2026)**
Raised by: Trial-to-paid conversion, module assignment, and workspace activation need a UI. The GAS Founder Panel handled this in V1.
Chosen: Deferred. Plan and module changes for existing workspaces are currently done via direct SQL. The V2 admin panel (with Grafana-style analytics on top) is a planned future phase with its own scope. It is not blocking the incident module work.
Why: No production subscribers needed module changes at this point. The SQL update is a one-line operation that Ceekay can run directly.

**Decision: Password complexity enforced at Pydantic schema layer, not service layer (September 7, 2026)**
Raised by: `RegisterRequest`, `AcceptInviteRequest`, and `ResetPasswordRequest` accepted any string as password with no length or character class requirements.
Chosen: `field_validator` on each schema class, shared `_validate_password` helper, compiled `_PW_RE` regex at module level. Minimum 8 characters, one uppercase, one lowercase, one digit, one special character. Enforced on all three password-setting paths.
Why: Schema-level validation rejects weak passwords before any service code or DB interaction runs, returning 422 with a human-readable reason. A shared helper prevents the three paths from drifting out of sync.

**Decision: Rate limiter key function uses CIDR-aware trusted proxy list, not raw get_remote_address (September 7, 2026)**
Raised by: `get_remote_address` reads `request.client.host`. Behind Render's load balancer, this is always the proxy IP, giving all users a shared rate limit bucket. An attacker connecting directly could also spoof `X-Forwarded-For` to rotate the key.
Chosen: Custom `_rate_limit_key` in `core_rate_limit.py`. `X-Forwarded-For` is only trusted when the direct TCP connection originates from an IP that matches an entry in `TRUSTED_PROXY_IPS`. Each entry is matched via `ipaddress.ip_network(strict=False)` supporting both exact IPs and CIDR ranges. `TRUSTED_PROXY_IPS` is stored as a plain comma-separated string in `.env` (not JSON array) to avoid a pydantic-settings parse error. A `trusted_proxy_list` property on `Settings` performs the split at runtime.
Render config: `TRUSTED_PROXY_IPS=10.0.0.0/8`. Local config: empty string or omitted.
Why: CIDR matching handles Render's load balancer IP changing without requiring a config update. Restricting XFF trust to verified proxy origins prevents IP spoofing. No new dependency, `ipaddress` is stdlib.

**Decision: attachment_url validated as HTTP/HTTPS URL at schema layer (September 7, 2026)**
Raised by: `PublicSubmitRequest.attachment_url` was `str | None` with no format constraint. Any string including `javascript:`, `file://`, or internal service paths was stored and could be rendered in the triage UI or fetched by future backend processes.

**Decision: Settings tab renamed from Risk Config to Taxonomy, Incident Severity & SLA moved after Risk Appetite (September 7, 2026)**
Raised by: "Risk Config" label was too technical and did not reflect that the tab covers all lookup and taxonomy configuration. "Incident Severity & SLA" was at the bottom of the tab list, far from related threshold configuration.
Chosen: Label changed to "Taxonomy" in `pages_Settings.tsx`. Tab id `tax` unchanged so any `?tab=tax` deep links continue to work. `inc-sev` tab moved to immediately after `appetite` in the TABS array. No backend change.
Why: Taxonomy is more accurate and user-facing. Grouping Risk Appetite and Incident Severity & SLA together signals that both tabs control threshold configuration.

**Decision: Severity dropdown in Add Incident modal and incidents filter bar driven by incident_severity_levels config, not hardcoded constant (September 7, 2026)**
Raised by: `SEVERITIES = ['Low', 'Medium', 'High', 'Very High']` was a hardcoded module constant in `pages_Incidents.tsx`. When a workspace configures custom severity labels in Settings, the add modal and filter bar showed the hardcoded list, completely disconnected from the configured levels.
Chosen: `useIncidentSeverity` imported into `pages_Incidents.tsx`. `severityLabels` derived from `config.data?.levels` sorted by `sort_order`, mapped to label strings. Feeds both the filter bar select and the `AddIncidentModal` `severities` prop. Cache is shared via the same TanStack Query key used by the settings tab.
Why: `incident_severity_levels` is the single source of truth for severity labels. The hardcoded constant was a wiring gap, not a design decision.

**Decision: incidents_by_category added as 14th parallel dashboard query (September 7, 2026)**
Raised by: The Exposure Impact Drivers block and the Incident Categories donut in `UnifiedSection` required incidents grouped by category with financial totals. The existing dashboard response had only `total_incidents.financial_total` (an aggregate with no category split). A Python integer literal `0` passed to `COALESCE(SUM(financial_impact), 0)` caused a `ProgrammingError` because SQLAlchemy bound `0` as `INTEGER` while `financial_impact` is `NUMERIC`.
Chosen: `_incidents_by_category` function added to `services/dashboard.py`. Groups non-deleted incidents by `COALESCE(category, 'Other')`, counts per group, sums `financial_impact`, orders by financial total using `nullslast(SUM(financial_impact).desc())` to avoid the NUMERIC/INTEGER type conflict. `float(r.financial_total or 0)` handles NULL in Python. Added as the 14th task in `asyncio.gather`. `IncidentCategoryBreakdown` Pydantic schema added to `schemas/dashboard.py`. `IncidentCategoryBreakdown` TypeScript interface added to `types/dashboard.ts`.
Why: Parallel execution adds no latency beyond the existing 13 queries. Grouping in SQL is correct. `nullslast` is the right fix for ordering a nullable NUMERIC column without a type-conflicting coalesce.

**Decision: Unified dashboard insight modals as module-level React components sharing parent computed data (September 7, 2026)**
Raised by: Four insight modals (Pressure Analysis, Incident Performance, Exposure Impact Investigation, Distribution Detail) existed in GAS but had no V2 equivalent. The four "View insights →" and "Distribution Detail →" buttons rendered but had no onClick and no modal target.
Chosen: Five module-level components added to `UnifiedSection.tsx`: `UnifiedModal` (generic backdrop/box/header shell), `PressureModalContent`, `OperationsModalContent`, `ImpactModalContent`, `DistributionModalContent`. `activeModal` state added to `UnifiedSection`. All modal content receives data as props from the parent's already-computed values, no extra API calls. `DistributionModalContent` holds its own `useState` for the Risk/Incident tab because it is module-level and may manage its own state. Distribution chart uses Recharts `BarChart` with `layout="vertical"` for horizontal category bars. `u-modal-*` CSS classes added to `src/index.css`.
Why: Module-level components comply with the rule against component definitions inside component bodies. Passing computed props avoids duplicate computation and keeps all dashboard logic in one place. The `UnifiedModal` shell is reusable across all four modals without prop-drilling the close handler into each content component.
Chosen: `field_validator` using `urllib.parse.urlparse`. Rejects any value where scheme is not `http` or `https`, or where `netloc` is empty. `None` passes through unchanged.
Why: stdlib only, no new dependency. Rejects the full range of dangerous schemes at deserialization time with a 422 before any DB write.

**Decision: All authenticated route files rate-limited with per-operation limits (September 7, 2026)**
Raised by: 11 route files had no `@limiter.limit` decorators. An authenticated user with a valid token could hammer any of these endpoints, including AI-calling routes, without any server-side throttle.
Chosen: `@limiter.limit` added to every handler in `routes_audit.py`, `routes_brief.py`, `routes_recycle.py`, `routes_settings.py`, `routes_lookup.py`, `routes_notifications.py`, `routes_presence.py`, `routes_matrix.py`, `routes_feedback.py`, `routes_appetite.py`, and `routes_dashboard.py`. Read endpoints: 60/minute. Standard writes: 10-20/minute. Destructive writes: 5-10/minute. AI-calling endpoints (exec-insights, run-snapshot, send-test brief): 3-5/minute. Presence heartbeat: 120/minute to accommodate multiple browser tabs per user.
Why: Consistent with the existing pattern on `routes_auth.py` and `routes_risks.py`. AI endpoints are capped tightly to limit Anthropic API cost from a single compromised or abusive authenticated account.

**Decision: Google OAuth validates via tokeninfo?access_token=, not userinfo endpoint (September 7, 2026)**
Raised by: The original implementation called Google's userinfo endpoint with the access token. This returns user info for any valid Google token regardless of which OAuth client issued it. A token from any other Google-connected app for the same user would pass.
Chosen: Call `https://oauth2.googleapis.com/tokeninfo?access_token=<token>`. This endpoint validates the token's authenticity and returns the `azp` (authorized party) claim, which is the OAuth2 client ID that minted the token. `azp` is validated against `settings.GOOGLE_CLIENT_ID`. `email_verified` must be `"true"`. No new dependency, uses existing `httpx`.
Note: `tokeninfo?id_token=` was attempted first. `useGoogleLogin` from `@react-oauth/google` uses the implicit OAuth2 flow and returns an access token, not a JWT ID token. The id_token path returned 401 from Google. Corrected to `access_token` path which is the right endpoint for this token type.
Why: Audience validation via `azp` ensures the token was issued specifically for this application. The userinfo endpoint has no such guarantee.

**Decision: Register endpoint always raises 409 on existing email, password correctness is never revealed (September 7, 2026)**
Raised by: The register function previously logged in a user if their email already existed and their submitted password was correct. A token response vs an error response on the register endpoint revealed whether a submitted password was correct for a given email, without going through the rate-limited login endpoint.
Chosen: Remove the password-match branch entirely. When an account with `password_hash` exists for the submitted email, `DuplicateResourceError` (409) is raised unconditionally. The invite path (no `password_hash`) retains its specific message directing the user to their invite link.
Why: Eliminates the credential oracle. The register endpoint's only valid outcome when the email exists is: tell the user to sign in. No authentication should occur through the register route.

**Decision: GoogleSignInButton resets pending state by awaiting parent onSuccess callback (September 7, 2026)**
Raised by: When the backend Google auth call failed, the Google button stayed permanently disabled until page refresh. `googlePending` was set to `true` on click and never reset because the child component did not await the parent's async `onSuccess` callback.
Chosen: `onSuccess` prop type changed to `(token: string) => Promise<void>`. Child's `useGoogleLogin.onSuccess` made `async`. Wraps `await onSuccess(r.access_token)` in try/finally. `googlePending` is reset to `false` in the finally block, running after the parent's full async operation resolves or rejects.
Why: The state controlling the button lives in the child. The only correct place to reset it is the child's own finally block, triggered after the parent's promise settles. Lifting state to the parent would require additional props and was unnecessary.

---

**Decision: Invite link broken by comma-separated FRONTEND_URL (September 10, 2026)**
Raised by: FRONTEND_URL was set to a comma-separated string for staging and production Render deployment. `services_user.py` used `settings.FRONTEND_URL` directly to build the invite link, producing a malformed URL containing the raw comma-separated string.
Chosen: `settings.FRONTEND_URL.split(',')[0].strip()` at the point of use in `services_user.py` line 86.
Why: The first URL is always the canonical production URL. `allowed_origins` already splits correctly for CORS. The invite link needs only one URL. One line, one file, no config change.

**Decision: Admin panel six bugs fixed in one session (September 10, 2026)**
Raised by: Audit of admin panel after delivery revealed six confirmed lapses: error summary all-time rather than 24h, 422 errors showing as [object Object], formatDate duplicated in three files, no topbar rendered in shell, no server-side token revalidation on load, flat UI identity.
Chosen: (1) All four queries in `get_error_summary` now include `.where(ApiErrorLog.created_at >= since)`. (2) `extractApiError` helper reads `response.data.error` then `response.data.detail` array then falls back to generic string. (3) Shared `admin/src/utils/format.ts` with `formatDate` and `formatDateLong`, local copies removed from three pages. (4) Shell renders topbar with page title from static pathname map and admin name from auth store. (5) Shell calls `adminAuthApi.me()` on mount and clears store on rejection. (6) `admin_src_index.css` updated: table headers navy weight 900, KPI numbers navy weight 900, card and page titles navy weight 800, radius 14px, shadow deepened.
Why: Each fix confirmed by reading the source file in session. No guesses.

**Decision: Payments module built admin-only, workspace-level billing (September 10, 2026)**
Raised by: No payment history, no receipts, and no billing records existed in V2.
Chosen: `payments` table (migration 050), `Payment` model, schemas, service, and routes. Recording a payment atomically sets `payment_active=True`, `payment_date`, `plan_expires_at` (12 months from paid date), and `plan=PAID` on the tenant in the same flush. Suspended workspaces blocked from receiving payments (403). Admin panel workspace drawer gets Settings and Payments tabs. Payment rows support inline edit and send-receipt. PDF receipt generated with ReportLab, SmartRisk logo fetched from public URL via httpx, dispatched via Resend as FastAPI BackgroundTask so HTTP response returns immediately. `recorded_by` on receipt always shows "SmartRisk Pulse", not the admin name.
Why: BackgroundTask costs nothing, requires no infrastructure, and the only failure mode is a missed receipt that the admin can resend. Admin-only first keeps scope contained.

**Decision: Operational Feed added to Unified Dashboard (September 10, 2026)**
Raised by: Dashboard had no real-time event narrative. ActivityFeed was risk-only.
Chosen: `IncidentFeedEntry` schema and type. `_incident_feed` as 15th parallel task in `asyncio.gather`. Derives synthetic event types from incident state: resolved, in-progress, escalated, created. `dashboard_OperationalFeed.tsx` new component with Risk/Incident toggle. Risk tab delegates to existing `ActivityFeed`. Mounted in `UnifiedSection` before AI card. `of-*` CSS classes in `src/index.css`.
Why: No migration. Incident feed derives from the incidents table at read time. 15th gather task adds no meaningful latency.

**Decision: Risk Appetite guide panel and threshold delete added (September 10, 2026)**
Raised by: AppetiteSettings had no guidance for new users and no way to remove a threshold.
Chosen: Collapsible `GuidePanel` with 5-step methodology, dynamic unset count in step 5. `DELETE /api/v1/appetite/{category}` route. `remove` mutation in `useAppetite` hook. `DeleteConfirmModal` matching `risks_DeleteModal.tsx` structure exactly. Remove button only on rows with an existing threshold. `apt-guide-*` and `apt-del-btn` CSS classes added.
Why: Guide collapsed by default to avoid disrupting returning users. Delete is permanent with no recycle bin since appetite thresholds are configuration not data.

**Decision: AI Anthropic calls wrapped in try/except on all unprotected surfaces (September 10, 2026)**
Raised by: `services_ai_incident.py` `_call_api` had no try/except. `services_ai_executive.py` API call had no try/except, only the parser was wrapped. Both surfaces propagated Anthropic timeouts and rate limit errors as unhandled exceptions, surfacing as 500.
Chosen: try/except added to both. `ValueError` raised on failure with a human-readable message. `ValueError` mapped to 422 in `_EXCEPTION_MAP` in `app_main.py` so the message reaches the client instead of the generic 500 handler.
Why: AI calls are the most likely source of 5xx errors in production. A timeout or rate limit should give the user a recoverable message, not a crash.

**Decision: Error log middleware skip list for noisy expected-failure endpoints (September 10, 2026)**
Raised by: `/api/v1/presence/heartbeat`, `/api/v1/submissions/triage/count`, `/api/v1/incident-severity/preview`, and `/api/v1/incident-severity/config` all fired 401 or 403 on token expiry or module mismatch. These poll on interval and generated dozens of error log DB writes per hour with zero diagnostic value.
Chosen: `_SKIP` tuple of `(path_prefix, status_code)` pairs in `middleware_error_log.py`. Any path starting with the prefix that returns the matching status is returned immediately before the DB write. 401 and 403 skipped for all four endpoint groups. Genuine 5xx on any of these still logs.
Why: Each endpoint is expected to return 401/403 under normal product conditions (expired token, wrong module). Logging them is noise that grows with active users and burns DB connections.

**Decision: Incident Severity settings shows upgrade card for non-incident workspaces (September 10, 2026)**
Raised by: Risk-only workspaces saw a generic "Failed to load incident severity configuration" error on the settings tab.
Chosen: `useAuthStore` check for `incident` in `claims.modules` before the error check. If not present, render a branded upgrade card pointing to `mailto:info@smartrisksheets.com`. The card also renders on API error since the error is caused by the missing module.
Why: A generic error message on a tab a risk-only user can navigate to is a poor experience. The upgrade card is informative and actionable.

**Decision: Password validation rules checklist replaces strength bar (September 10, 2026)**
Raised by: The strength bar scored entropy while the backend validator checked specific character classes. A user could see "Strong" from the bar and receive a 422 from the backend. The [object Object] bug in `services_api.ts` also meant 422 detail was never surfaced.
Chosen: `validatePassword` in `utils_validation.ts` now checks all five backend rules (length, uppercase, lowercase, digit, special character). `getPasswordRules` returns a live rule state for the checklist. `PasswordRules` module-level component replaces `StrengthBar`. Applied to `/register` and `/accept-invite`. `src/index.css` pwd-strength classes replaced with pwd-rules and pwd-rule classes. `services_api.ts` 422 handler now checks `typeof backendMessage === 'string'` before creating Error, preventing array-to-string coercion.
Why: Checklist tells the user exactly which rule is unmet before submission. Eliminates the gap between what the UI signals and what the backend enforces.

**Decision: Register page duplicate email shows upgrade banner not error (September 10, 2026)**
Raised by: A 409 from the register endpoint showed a generic error string. The correct UX for an existing account is a prompt to sign in.
Chosen: Catch block inspects the error message for "already", "duplicate", or "registered". On match, sets `existingAccount` state which renders a teal banner with a "Sign in instead" link pre-filled with the typed email. Separate from the generic error state.
Why: A banner with a direct action is more useful than an error string. The sign-in link removes all friction for the user.

**Decision: Google OAuth redirect on register checks workspaces.length (September 10, 2026)**
Raised by: An existing user clicking "Continue with Google" on /register was redirected to /workspaces/create because the page only checked `requires_workspace_select`, not whether the user already had workspaces.
Chosen: `result.workspaces && result.workspaces.length > 0` check added before the create redirect. Existing users with one workspace go to `/`, new accounts go to `/workspaces/create`.
Why: `workspaces: []` from the backend is the reliable signal for a brand new account. No backend change needed.

**Decision: Workspace quota surfaced in sidebar and workspace picker (September 10, 2026)**
Raised by: Users had no visibility into how many workspaces they could own or how many they had used. The "New workspace" button was gated on plan being TRIAL, which was wrong after the max_workspaces change.
Chosen: `GET /api/v1/workspaces` response meta extended with `owned` and `limit`. `WorkspacePicker` uses raw `api.get` (not `apiGet`) to access meta and populates `workspaceQuota` in `authStore`. Sidebar renders quota pill for Owners only when quota is loaded. `canAddWorkspace` gates the sidebar add button. WorkspacePicker "New workspace" button gated on `atLimit` from quota, not `isTrial`.
Why: `apiGet` strips the envelope and returns only `res.data.data`, discarding meta. Raw `api.get` is the correct call when meta is needed alongside data.

**Decision: max_workspaces column on accounts, workspace creation enforces account limit (September 10, 2026)**
Raised by: Workspace creation limit was derived from plan config constants. No per-account flexibility existed. Enterprise consultants needing more than 3 workspaces had no supported path.
Chosen: Migration 051 adds `max_workspaces INTEGER NOT NULL DEFAULT 1` to accounts. Workspace creation reads `account.max_workspaces` directly. Admin panel Platform Users page gets `WorkspaceLimitCell` inline editor. `PATCH /api/admin/platform-users/{account_id}/workspace-limit` route. Default is 1 (trial and standard), admin sets higher for enterprise.
Why: Per-account limit is flexible without requiring a new plan tier or code change. Admin sets the number to whatever is commercially agreed.

**Decision: Enterprise accounts create PAID workspaces by default, with initial plan_expires_at (September 10, 2026)**
Raised by: Accounts with max_workspaces above 1 were commercially approved for enterprise. New workspaces created by these accounts still appeared as TRIAL.
Chosen: `is_enterprise = account.max_workspaces > 1`. If true, new tenant gets `plan=PAID`, `payment_active=True`, `plan_expires_at = date.today() + 365 days`. First payment recording overwrites plan_expires_at with the exact paid date plus 12 months.
Why: An enterprise-approved account creating a workspace should not see a trial UI. The initial 365-day expiry is a placeholder that prevents NULL in the admin table until the first payment is recorded.

**Decision: CASCADE ON DELETE added to all tenant FK constraints (migration 052) (September 10, 2026)**
Raised by: 12 tables had `REFERENCES tenants(id)` without `ON DELETE CASCADE`. A direct tenant DELETE raised FK constraint violations, making automated trial cleanup and admin workspace deletion impossible without manual ordering.
Chosen: Migration 052 drops and recreates all 12 FK constraints with `ON DELETE CASCADE`. `payments` and `report_templates` already had cascade. Migration is 12 separate `ALTER TABLE` statements, one per table, each in its own `op.execute()`.
Why: Cascade is the correct behaviour for child data owned by a tenant. When a tenant is deleted, all its data should be deleted atomically. Without cascade, every deletion path requires manual ordering or risks leaving orphan rows.

**Decision: Trial cleanup job uses 30-day grace period, 4 reminder emails (September 10, 2026)**
Raised by: 14-day grace was discussed initially. 30 days was chosen as more appropriate for a B2B risk management product where customers may be on leave or waiting on budget approval. Industry standard is 30 days.
Chosen: `_REMINDER_DAYS` at days 1, 14, 25, 29. `_DELETE_AFTER_DAYS = 30`. Reminders tracked via audit_log with `action = "TRIAL_EXPIRY_REMINDER"` and marker in summary to prevent duplicates on scheduler retry. Job runs daily at 05:00 UTC.
Why: 30 days gives genuine time to respond. 4 reminders escalate from informational to urgent. Audit log tracking avoids duplicate sends without requiring a new table.

**Decision: PAID workspaces never touched by trial cleanup, never degrade to TRIAL (September 10, 2026)**
Raised by: Question raised whether paid workspaces with an expired plan_expires_at would fall back to TRIAL behaviour or be caught by the cleanup job.
Confirmed: Trial cleanup query filters `Tenant.plan == "TRIAL"` explicitly. PAID workspaces are never in scope. The expiry gate in `core_dependencies.py` only fires for `plan == "EXPIRED"` (manually set by admin) or `plan == "TRIAL"` with an expired trial date. A PAID workspace with an expired plan_expires_at continues to work until the admin explicitly sets plan to EXPIRED or SUSPENDED. No code downgrades PAID to TRIAL. Admin panel now shows EXPIRED as a selectable plan option with an inline warning about immediate lockout.

**Decision: Workspace owner identity added to admin workspace list (September 10, 2026)**
Raised by: Admin workspace table showed no information about which account owned each workspace. Search had no way to filter by account.
Chosen: `list_workspaces` query in `services_admin_panel.py` adds `.outerjoin(Account, Account.id == Tenant.created_by)` and selects `Account.email.label("owner_email")` and `Account.name.label("owner_name")`. GROUP BY extended to include Account columns. `owner_email` and `owner_name` added to `AdminWorkspaceListItem` schema and TypeScript type. Owner column added to workspace table in admin. Search filter extended to match on owner_email and owner_name.
Why: Owner identity is essential for support and commercial operations. The join is on `Tenant.created_by`, not on WorkspaceMember, which is the correct source of the owning account.

---

## Session 22: September 11, 2026 — Report Engine Upgrade

**Decision: Central facts/evidence layer introduced as single source of truth (September 11, 2026)**
Raised by: Report engine computed metrics independently in multiple places. AI prompts invented owners, dates, percentages and trends without any constraint. Trend language appeared in reports with only one snapshot.
Chosen: `services/report_facts.py` new file. `ReportFacts` dataclass takes `ReportContext` and computes all counts, scores, governance, and assurance state in `__post_init__`. All block compute functions and AI prompts draw from this object. Nothing recalculates independently.
Why: One source of truth eliminates contradictions between blocks. Guards (`allow_trends`, `allow_percentages`) are enforced uniformly rather than per-function. AI evidence slice is a pre-computed, bounded dict, not raw ORM data.

**Decision: allow_trends requires >=2 snapshots, allow_percentages requires >=5 risks (September 11, 2026)**
Raised by: Reports claimed trends with one data point and used percentages on registers of 2-3 risks.
Chosen: `allow_trends = len(ctx.snapshots) >= 2`. `allow_percentages = len(ctx.all_risks) >= 5`. Both derived from `ReportFacts` properties. Trend blocks return `_TREND_SUPPRESSED` sentinel dict when `allow_trends` is False. AI prompts receive both flags and are instructed to suppress the relevant language.
Why: A single data point cannot constitute a trend by any statistical standard. Percentage framing on very small datasets creates false precision. These are hard guards, not soft suggestions.

**Decision: Appetite status computed as Exceeds/Near/Within using 80% Near boundary (September 11, 2026)**
Raised by: `AppetiteThreshold` stored one threshold per category but no code ever compared a risk's residual against it. The report could not flag appetite breaches.
Chosen: `_compute_appetite_status(residual, threshold)` in `services/report.py`. `residual > threshold` = Exceeds. `residual >= threshold * 0.80` = Near. Otherwise Within. `None` when no threshold is configured for the category. 80% boundary confirmed by user on September 11, 2026. `_NEAR_APPETITE_RATIO = 0.80` named constant in source.
Why: 80% matches the SLA threshold pattern already used elsewhere in the product. It gives a meaningful amber warning state. Zero-threshold edge case returns Exceeds for any nonzero residual (zero tolerance means any exposure breaches it).

**Decision: Incidents module gate on reports via tenant.modules column (September 11, 2026)**
Raised by: Incident blocks returned `total: 0` when the module was disabled, making it appear the organisation had a perfect incident record rather than no measurement.
Chosen: `incidents_enabled = 'incident' in tenant.modules` derived in `build_context`. Added to `ReportContext`. All four incident compute functions return `_INCIDENT_SUPPRESSED` sentinel dict when False. PDF `build_pdf` loop renders a "Not generated" card via `_render_suppressed_note()` for suppressed blocks rather than silently skipping. `_render_suppressed_note()` shows reason and how to enable.
Why: "0 incidents" and "unmeasured" are materially different statements in a risk report. Silent omission is worse than a clear "not enabled" card. The suppressed card maintains report completeness while being accurate about data availability.

**Decision: Recommendations are now fully deterministic, removed from AI blocks (September 11, 2026)**
Raised by: AI `recommendations` prompt asked it to generate `Owner: [Relevant role or function]` and `Due: [e.g. 7 Days]` freely. Hardcoded fallbacks in `compute_recommendations` used "Operations Lead" and "Risk Manager" as invented owner names.
Chosen: `recommendations` removed from `_AI_BLOCKS`. `compute_recommendations` rebuilt: owner always comes from the register (top owner of high-risk items) or "Not specified" when no authoritative source exists. Every recommendation has a `trigger` field (the evidence fact that generated it) and a `completion_criterion` field (what done looks like). Appetite breaches generate their own dedicated recommendation. AI prohibition rules in `_EVIDENCE_RULES` block owner invention.
Why: Invented owners in a governance document are a credibility failure. A client seeing "Operations Lead" for a specific risk finding that has a real owner in the register would immediately distrust the report. Owners must trace to the register or be absent.

**Decision: AI evidence rules and guard rules added to every prompt (September 11, 2026)**
Raised by: AI prompts had no prohibition rules. The AI could and did invent percentages when `allow_percentages` was False and claim trends when `allow_trends` was False.
Chosen: `_EVIDENCE_RULES` static constant appended to every system prompt via `_call`. `_guard_rules(fs)` generates dynamic instructions based on `allow_trends`, `allow_percentages`, and `incidents_enabled` flags from the fact slice. Both are prepended to the system prompt. `_build_prompt` rebuilt to include these in every block.
Why: The AI cannot enforce rules it is not given. Static rules cover the invariants (no invented owners, no invented IDs, no fabricated figures). Dynamic guard rules cover the data-dependent invariants (trend language only when evidence exists).

**Decision: Plus Jakarta Sans as PDF brand font, registered via bundled TTF files (September 11, 2026)**
Raised by: PDF used Times-Bold for the cover title and Helvetica throughout all other blocks. The result was visually inconsistent and dated.
Chosen: `services/report_fonts.py` new file. Font path resolved relative to `app/services/report_fonts.py` via `Path(__file__).resolve().parent.parent / "static" / "fonts" / "plus-jakarta-sans"`. Four weights: Regular, Medium, SemiBold, Bold. `register_fonts()` is idempotent, logs a clear diagnostic if files are missing, falls back to Helvetica gracefully. `_apply_jakarta_fonts()` in `pdf_report.py` migrates all named `_S` styles in-place after registration. Inline styles in renderer functions updated to use `f_regular()`, `f_medium()`, `f_semibold()`, `f_bold()` resolver functions. Typography hierarchy: Bold = KPI numbers; SemiBold = section headings, card titles; Medium = labels, metadata; Regular = body, narrative. Cover title changed from Times-Bold to Jakarta-Bold. `.gitignore` confirmed safe for `.ttf` files. Font files committed to repo at `backend/app/static/fonts/plus-jakarta-sans/`.
Why: Jakarta Sans is a clean, modern, enterprise-appropriate geometric sans-serif. Consistent with the React frontend's intended aesthetic. All four weights allow full typographic hierarchy without mixing font families.

**Decision: Risk heat map added as new PDF block (September 11, 2026)**
Raised by: The implementation guide listed `risk-heat-map` as a required missing block. The report had no spatial view of the register.
Chosen: `compute_risk_heat_map` in `services/report.py`. Likelihood × impact grid. Cells coloured by band index using very light tints of the semantic colours (print-safe). Risk short IDs (first 8 chars of UUID) shown inside each cell, stacked, up to 2 then "+N more". Empty cells show a muted dot. Unplaced risks (no likelihood or impact score) counted and surfaced as an amber note. Legend uses coloured squares with band label text. `_render_risk_heat_map` in `services/pdf_report.py`. Block key `risk-heat-map`, label `Risk Heat Map`.
Why: The heat map is the most readable spatial summary of the register. Clients understand likelihood × impact grids intuitively. The print-safe colour scheme ensures the block is useful in greyscale printed copies.

**Decision: Methodology block added as new PDF block (September 11, 2026)**
Raised by: The report had no block explaining what evidence it was based on, whether trend analysis was available, or whether the residual model matched the Pulse engine.
Chosen: `compute_methodology` builds from `ReportFacts`. Three sections: Report Evidence Basis (active risks, snapshot count, trend/percentage/incident flags), Residual Model (Pulse engine comparison, avg supplied vs avg Pulse), Assurance Coverage (controls untested, unasserted). `_render_methodology` in `services/pdf_report.py` uses two-column label/value tables with status symbols (✓ and ⚠). Block key `methodology`, label `Methodology`.
Why: A report that does not explain its own evidence basis is incomplete as a governance document. Auditors and boards need to understand what the report can and cannot claim.

**Decision: Page breaks controlled via CondPageBreak and KeepTogether (September 11, 2026)**
Raised by: Block headers were appearing at the bottom of pages with no content below them. Blocks were splitting at awkward points.
Chosen: `CondPageBreak(40 * mm)` inserted before every block in the `build_pdf` loop. `KeepTogether` wraps the first three elements of each block so the header and its first content element are never separated by a page break.
Why: `CondPageBreak` is the correct ReportLab primitive for this pattern. 40mm is enough to always include at least one content row after the block header. `KeepTogether` on the first three elements avoids wrapping large blocks (which would force page breaks mid-content) while protecting the header.

**Decision: Wrong-PIN 401 bypasses token refresh interceptor (September 11, 2026)**
Raised by: A wrong workspace PIN returned 401. The axios interceptor treated this as an expired token, attempted a refresh, and depending on the refresh result either redirected the user to `/workspaces` or showed "Request failed with status code 401" instead of the actual PIN error message.
Chosen: `isPinVerifyCall = originalRequest?.url?.includes('/auth/verify-pin')` added to the response interceptor. When this flag is true, the interceptor skips the refresh entirely, extracts `error.response?.data?.error`, and rejects with `new Error(msg)`. The PIN page catch handler then receives the correct backend message.
Why: A 401 from `/auth/verify-pin` always means wrong PIN or locked workspace. It never means an expired token. Treating it as a token error is a category error. The fix is surgical and does not affect any other endpoint.

**Decision: PIN lockout messages now include attempt count and actual remaining time (September 11, 2026)**
Raised by: Wrong PIN always showed "Incorrect PIN" with no indication of how many attempts remained. After the 5th wrong attempt, the workspace locked silently and the user still saw "Incorrect PIN" with no indication of why subsequent attempts were blocked. The locked message always said "15 minutes" even if the lockout happened 13 minutes ago.
Chosen: Wrong PIN now says "Incorrect PIN. X attempt(s) remaining before lockout." On the 5th wrong attempt: "Incorrect PIN. This workspace is now locked for 15 minutes." Already locked: actual remaining minutes computed from `pin_locked_until - now`, rounded up, shown as "Try again in N minute(s)."
Why: Users need actionable information. Knowing they have 2 attempts remaining changes behaviour (they will pause and recall the PIN rather than guess again). Knowing the actual remaining lockout time is more trustworthy than a static "15 minutes" that is always wrong.

**Decision: VerifyPin page shows visual error state on wrong PIN (September 11, 2026)**
Raised by: Wrong PIN cleared the digits but gave no visual signal on the boxes themselves that an error had occurred. The only feedback was the text message below.
Chosen: `isError` boolean state. `.err` CSS class applied to all six boxes simultaneously when `isError` is true. Cleared on the first keypress of the next attempt. `.pin-box.err` added to `src/index.css`: red border (#ef4444), red glow (rgba 15% alpha), light red background (#fff8f8).
Why: The digit boxes are the user's focus point. A red border directly on the boxes is faster to process than reading error text below. The error clears immediately on next input so it never lingers past its usefulness.

**Decision: Triage promote form owner field changed from text input to lookup dropdown (September 11, 2026)**
Raised by: The promote-to-register form had a free-text owner input while the main risk form uses a dropdown populated from `lookups.risk_owner`. Owners entered via the triage form bypassed the lookup and could create inconsistencies in the register.
Chosen: `useLookups` imported in `pages/TriageQueue.tsx`. Owner field changed to `<select>` with `lookups?.risk_owner` options, matching the `RiskForm` pattern exactly. Fallback option preserves any pre-filled value from the submission if it is not in the lookup list.
Why: Owner values should come from the configured lookup list to maintain consistency across the register. A free-text field allows arbitrary strings that do not match any existing owner, breaking downstream filtering and reporting.

Why: The cover_body is one large Table. Any overflow causes ReportLab to split it, creating a near-blank page 2 with only the metadata footer. The adjusted estimate brings total height back within the frame.

**Decision: Control effectiveness None and 0 are now semantically distinct (September 17, 2026)**
Raised by: The dropdown labelled "None" with value 0, meaning not-assessed and zero-effectiveness were indistinguishable in the DB, scoring, and avg control strength calculations.
Chosen: None sends null (not assessed, excluded from avg), 0 sends integer 0 (assessed, zero effectiveness, included in avg). RiskRow now preserves null instead of collapsing to 0. All numeric comparisons on control_effectiveness guarded with is not None before comparison. Dropdown labels renamed to professional descriptors matching GRC language.
Why: A risk with no controls assessed and a risk where controls are confirmed ineffective carry different management implications. The distinction is necessary for accurate posture classification and avg control strength calculation.

**Decision: Posture classification layer added to AI report engine (September 17, 2026)**
Raised by: The AI had no signal about how serious the current risk state was before writing narrative. It could produce alarm language for a controlled register or underplay a real appetite breach.
Chosen: _derive_posture() in services_report_facts.py computes one of four levels: controlled, watch, elevated, breach. The level is exported in build_fact_slice under governance.posture. _guard_rules in services_ai_report.py maps each level to a specific tone instruction prepended to every AI system prompt.
Why: Tone calibration must be data-driven. A controlled posture and a breach posture require fundamentally different language. Hard-coding this in the prompt without a computed signal produces inconsistent output.

**Decision: Exposure index denominator uses matrix config instead of hardcoded 25 (September 17, 2026)**
Raised by: Exposure index was hardcoded to /25, assuming a 5x5 matrix. A workspace with likelihood_scale=4 would never exceed 80% exposure even when all risks were at maximum severity.
Chosen: _residual_max(mc) helper added to services_report.py. Computes likelihood_scale * impact_scale from MatrixConfig. Used in compute_exposure_index, compute_exposure_trend, snapshot delta, services_risk.py get_stats, and services_report_facts.py.
Why: The denominator must match the ceiling the workspace's matrix actually permits. Hardcoding 25 is only correct for a 5x5 matrix.

**Decision: FreshTip and HoverTip replace data-tip CSS tooltips in risk table (September 17, 2026)**
Raised by: The freshness tooltip was missing from the residual column. The appetite and decision columns used a basic CSS data-tip tooltip with a navy background.
Chosen: FreshTip rebuilt as a fixed-positioned React component using existing CSS classes (fresh-tip, fresh-tip-title, fresh-tip-sub, fresh-tip-row). HoverTip added as a generic variant using the unevidenced neutral style. Both follow mouse position via onMouseMove. All data-tip usages in the table removed.
Why: The fixed-position custom tooltip avoids z-index and overflow clipping issues that affect CSS ::after tooltips inside table cells. The colour-coded design communicates state at a glance without reading the text.

**Decision: Login page redesigned with numbered steps and segmented tabs (September 17, 2026)**
Raised by: The left panel used icon bullets that did not clearly communicate the three-step workflow. Create account was a separate link with no visual connection to the sign in form.
Chosen: Left panel replaced with numbered steps (import register, set matrix, generate report), connector lines between steps, and a "2 weeks full access" badge. Right panel gains a segmented Sign in / Create account tab control. Clicking Create account navigates to /register. All auth submit buttons switched from navy to teal background.
Why: The steps design communicates value and workflow more directly than feature bullets. The segmented tab gives a clear visual affordance for both paths without duplicating the register form.

**Decision: AI sector injection guard added and {ind} removed from three block system prompts (September 21, 2026)**
Raised by: AI was attributing industry-specific mechanisms (e.g. "in a Finance sector context, lending volume signals...") to generic risk descriptions that contained no such detail. The industry persona was being used as licence to invent sector-specific causal language.
Chosen: Guard rule appended to `_guard_rules` in `services_ai_report.py` explicitly stating that any industry or sector named in the persona is for tone only, not evidence. `{ind}` removed from system prompt persona for `top-risks`, `top-emerging-risks`, and `major-incidents` only. Evidence anchor added to user prompts for all three: "Base every claim only on each risk's/incident's own description field." `{ind}` retained in `ai-exec-summary` and `executive-commentary` which reason about the organisation holistically rather than individual item descriptions.
Why: Two separate injection paths carry sector information into the prompt: `{ind}` from `tenants.industry` in the persona, and `policy_industry` from AI settings injected via `combined_policy`. The guard covers both. Removing `{ind}` from the three data-specific blocks is a secondary hard defence. The distinction between org-level blocks (keep `{ind}`) and item-level blocks (remove `{ind}`) preserves legitimate industry context where appropriate.

**Decision: Narrative review modal replaces inline textarea in report preview (September 21, 2026)**
Raised by: The inline textarea was too small to comfortably read or edit AI-generated narratives. Users had no clear indication the text was editable or that AI output should be reviewed.
Chosen: `NarrativeReviewModal` component added at module scope in `ReportPreview.tsx`. Triggered by a "Review & Edit" button on a collapsed preview row. Modal shows full text in a large textarea with an amber disclaimer banner linking to AI Settings. Save writes back via `onEdit`. All blocks that previously used inline textareas or `NarrativeTA` now route through the modal.
Why: A modal gives the full viewport width for editing long narratives. The disclaimer and AI Settings link address the "AI can make mistakes" communication gap without cluttering the canvas.

**Decision: AI-not-run prompt added before PDF export and email (September 21, 2026)**
Raised by: Users, especially new ones, could click Download PDF without having run Generate AI, producing a report with no narrative content and no warning.
Chosen: Before PDF download and before the email modal opens, `ReportBuilder` checks if any AI-capable block is in `activeBlocks` and `aiData` is empty. If so, a confirmation is shown: "You haven't run Generate AI. Your report will export without AI narratives. Continue anyway?" Cancel returns to the builder. OK proceeds normally. `AI_BLOCKS` constant added to `src/types/report.ts` as a `Set<BlockKey>` to make this check precise and type-safe.
Why: The check is non-blocking. Users who intentionally skip AI (e.g. fully manual reports) are not prevented from exporting. The prompt only fires when the combination of AI blocks selected and empty aiData suggests an accidental omission.

**Decision: Methodology block crash on None control_effectiveness fixed (September 21, 2026)**
Raised by: The methodology block silently failed to render in preview for any workspace with at least one risk where control_effectiveness was not assessed (null). The block showed the placeholder text as if preview had not been run.
Chosen: `residual_model_matches_engine`, `supplied_model_is_subtractive`, and `pulse_residuals` in `services_report_facts.py` all filtered on `r.control_effectiveness > 0` without a prior None check. In Python 3, `None > 0` raises TypeError. The exception was caught by the block dispatch try/except in `get_report_data`, leaving `block_data['methodology']` unset. Fix adds `r.control_effectiveness is not None` guard before the comparison in all three methods.
Why: The None/0 distinction introduced in session 23 correctly preserved null in RiskRow but the three methods in report_facts were not updated to handle it. Any workspace using the Set Controls feature (which exists specifically for None control_effectiveness) would trigger the crash.



**Decision: RLS lockdown on every public table (September 28, 2026)**
Raised by: The anon key is compiled into the frontend bundle, and a direct call to the Supabase REST API with it returned account emails. Every table was readable and writable without going through FastAPI.
Chosen: RLS enabled on all public tables with no policies. All privileges, and default privileges for future tables, revoked from `anon` and `authenticated`. Every new table enables RLS and revokes those roles in its own migration, inside a role-exists check so it also runs on local PostgreSQL. The setup document was corrected: tenant isolation is enforced by FastAPI, not by RLS.
Why: FastAPI connects as the table owner, which bypasses RLS, so the API is unaffected while the Data API is closed completely. No frontend code reads tables through the Supabase client, so nothing depended on it.

**Decision: Stored trial end date and manual workspace deletion (September 28, 2026)**
Raised by: Trial expiry was computed three different ways (hardcoded 14 days in the JWT, a config value in the admin panel, and `plan_expires_at` in the cleanup job, which was never set for trials). Admins also needed to extend trials.
Chosen: `tenants.trial_ends_at` is the single source. Admins extend from the workspace drawer, from today if the trial has already lapsed. The cleanup job never deletes: it sends only the latest due reminder, ties reminder markers to the trial end date, starts its grace clock no earlier than `TRIAL_CLEANUP_START_DATE`, and supports a dry run. Deletion stays a manual admin action.
Why: Pointing the old job at a real date would have hard-deleted every long-expired trial on its first run. Manual deletion keeps an irreversible action with a person.

**Decision: One backend function per derived status (September 28, 2026)**
Raised by: The dashboard computed health, pressure and confidence in the browser, SLA meant three different things, and the "Critical" severity filter matched a level that does not exist by default.
Chosen: `app/services/risk_status.py` defines appetite position, stale, undecided, past target, evidenced and contradicted. Health (exposure 30, appetite 25, control assurance 20, incident performance 20, register integrity 5) and pressure (elevated 40, appetite breaches 25, open incident load 20, decision backlog 15) are computed in `services_dashboard.py`. Suppressed components are re-weighted; when all are suppressed the status is "No data". Dashboard incident health reuses the incident module's `get_stats`.
Why: Every surface reads the same function, so the dashboard, modals, reports and AI brief cannot disagree, and a rule changes in one place.

**Decision: Incident to risk category mapping (September 28, 2026)**
Raised by: Default risk and incident category lists share only "Compliance", so matching by name would have reported almost every incident as a register blind spot.
Chosen: `lookups.incident_category_map` (JSONB) maps each incident category to one or more risk categories, validated and pruned on save, with a same-name fallback when unmapped. A category is covered only when a mapped risk category holds at least one risk. Read only through `covering_risk_categories`.
Why: A column beside the lists it connects saves in the same patch and needs no new table. The coverage rule means mapping to an empty category still counts as a gap, because nothing on the register watches it.

**Decision: Severity and scale come from workspace settings (September 28, 2026)**
Raised by: Severity labels and a 0 to 25 scale were hardcoded, so a renamed level dropped out of scoring and a 4x4 matrix accepted appetite thresholds that could never be exceeded.
Chosen: `get_severity_ranks` orders configured levels; the two most severe count as "high or above" everywhere. Exposure uses `likelihood_scale × impact_scale`. Appetite thresholds are validated against that maximum, and the matrix cannot shrink below existing thresholds.
Why: Workspaces configure both, so code that assumes defaults silently produces wrong numbers for anyone who changed them.

**Decision: Evidenced means independently asserted (September 28, 2026)**
Raised by: The assertion source is a select that defaults to Self-assessed, so a rule of "has an asserter" was true for almost every risk and made evidence meaningless.
Chosen: A rating is evidenced when tested within 12 months and asserted by Independently tested or External audit. Fields renamed to `independently_asserted` and `assertion_source`.
Why: A rating of 5 removes all inherent severity from the residual, so an unverified self-assessment is the largest assumption on the register and must be visible as such.

**Decision: Stored executive brief with fingerprint staleness (September 28, 2026)**
Raised by: The brief lived in component state and was lost on navigation, and JSON output from the model broke on quotes inside prose.
Chosen: One brief per workspace in `dashboard_briefs`, with a SHA-256 of the exact facts sent to the model. The dashboard payload returns it with `stale` set when the current facts no longer match. The model returns plain paragraphs, at most two and 80 words, escaped server-side with only `<b>` re-allowed.
Why: A board-level brief must survive navigation and must never silently describe figures that have changed. Plain text removes the escaping failure entirely.

**Decision: Deep links and shared feed configuration (September 28, 2026)**
Raised by: Dashboard modal rows needed to open a specific risk or incident, and the feed's wording and colours were locked inside two component files, blocking a merged view.
Chosen: `/risks?risk=`, `?edit=`, `?new=1&category=` and `/incidents?incident=` open the record once and clear themselves from the URL; Add Risk from a link is URL-driven so no state is set inside an effect. Feed wording, tiers and badges moved to `src/utils/feedEvents.ts`, tier colours to CSS classes, with a shared `FeedEventRow` and an All view.
Why: Clearing the parameters stops refresh or back from reopening records. Moving configuration out of component files follows the project rule and lets one row render both event types identically.

**Decision: Unified dashboard visual alignment to mock (October 1, 2026)**
Raised by: Card titles were too light, residual risk showed one decimal, Category Overlap grew with every finding, donuts were small, and the trend chart used two Y axes.
Chosen: `.im-label` uses `var(--text)`, weight 700 and letter spacing, which also darkens titles on the Risk and Incident dashboards and IncidentStatCards for consistency. Residual risk on the health card uses `Math.round`, matching the register precedent. Category Overlap renders only the first backend finding. Donuts use a fluid width, 210px height, a 72/100 radius, no padding angle, and start at 12 o'clock. The trend chart uses a single Y axis, the legend sits below the chart, the "snapshots held" text is removed, and the height is 230px via the scoped modifier `.dash-chart-wrap.im-trend-chart`, so IncidentSection keeps 165px. The Operational Feed "All" tab already capped at 3 rows, so no change was needed.
Why: Matches the approved mock. With a single axis, a very high incident count can flatten the residual line. That trade-off was accepted for readability.

**Decision: Table edge padding standard (October 1, 2026)**
Raised by: The first column text touched the navy header edge and card border in several tables.
Chosen: The global `table thead th` paints the navy header with `!important` colours but non-important padding. So `.u-modal-table`, `.apt-guide-table`, `.sev-map-table`, `.sev-preview-table` and `.inc-driver-table` won with zero left padding. A block at the end of `index.css` sets `padding: 10px 12px` on their headers and 12px on the edge cells, using `table.<class>` selectors so it wins regardless of file order. `.sev-preview-table` uses 6px horizontal header padding plus a `.sev-preview-scroll` wrapper, because it sits in a narrow panel and overflowed its card.
Why: One grouped rule fixes all five tables. Raising specificity avoids order fragility, which caused the first attempt to fail on `.inc-driver-table` (its rule sits later in the file).

**Decision: Triage Accept folded into Promote, accept endpoint removed (October 1, 2026)**
Raised by: A user filled most of the promote form, cancelled, and returned to find the submission gone and no triage actions available.
Chosen: Accept previously called the backend immediately, which set the status to `accepted` before the scoring form opened. Cancel only hid the form, so the record was stranded: `accepted` with no linked risk, hidden from the pending-only queue, and with all action buttons hidden. Accept now only opens the form. `promote()` moves a submission from `pending` straight to `accepted` in one transaction. The `/accept` route, `triage_accept` service, `triageAccept` and `useTriageAccept` were removed. Stranded rows were reset with a one-off SQL update (`status = 'accepted' AND promoted_risk_id IS NULL` back to `pending`).
Why: A half-accepted state can no longer exist. Keeping a standalone accept endpoint would have left the stranding path reachable through the API.

**Decision: Triage status guard with row lock (October 1, 2026)**
Raised by: Integrity gap. Triage actions did not check the current status, so double clicks or two triagers could create duplicate risks or send duplicate emails.
Chosen: `_get_pending_sub` replaces `_get_sub_or_404`. It selects with `with_for_update()` and raises `DuplicateResourceError` (409) unless the status is `pending`. Merge, reroute, close and promote all use it.
Why: The row lock serialises concurrent actions. The second request waits, then fails cleanly. The existing exception map already returns 409 in the standard envelope.

**Decision: Triage drafts stored in browser storage (October 1, 2026)**
Raised by: Cancelling or navigating away from a triage panel discarded all entered values.
Chosen: `src/utils/triageDraft.ts` stores one draft per submission under `sr-triage-draft:{tenantId}:{submissionId}`. An effect autosaves while a panel is open and content exists. Cancel and the modal X keep the draft. Only Discard or a successful action clears it. Reopening restores the fields and the panel. The inbox shows a Draft pill. Drafts for submissions no longer pending are pruned when the queue loads. `TriageAction` derives from `TriageDraftAction`.
Why: Browser storage needs no migration and follows the existing import-mapping pattern. The cost is that drafts are per browser and not shared between triagers, which was accepted. Restoring through one `applyDraft` also fixed promote fields leaking between submissions.

**Decision: Promote category is a combo box with canonical spelling (October 1, 2026)**
Raised by: Free-text categories created near-duplicates, and risks under a new category silently had no appetite threshold.
Chosen: The promote form uses an input with a datalist sourced from `lookups.category`, and shows a hint when the value is new (no threshold until one is set). `ensure_category` now returns the canonical spelling, matching case-insensitively, and `promote()` calls it before creating the risk. It also builds on `_effective_list`. Previously an untouched workspace saved a list containing only the new category, which wiped every default category workspace-wide.
Why: Submitted risks often need categories that do not exist yet, so free text stays available. Canonical matching and the visible hint prevent duplicates and appetite blind spots.

**Decision: Risk register export is CSV only, with user-chosen columns (October 1, 2026)**
Raised by: The PDF option only redirected to the Report Builder. The CSV exported 11 of 30+ fields, broke on commas, ignored the Selected scope, and silently capped at 1,000 rows.
Chosen: `src/utils/riskExport.ts` holds a fixed-order column registry (every `Risk` field except `tenant_id` and `level_index`), escapes every cell, guards formula injection (a leading `= + - @`, tab or CR gets a `'` prefix on text cells only), and adds a UTF-8 BOM and CRLF line endings. The column choice is remembered per workspace under `sr-export-cols:{tenantId}`. The export pages through the API, "Current filters" reuses `riskParams`, and "Selected" uses `selectedIds`. Headers for importable fields match the import auto-map: "Date Logged" and "Mitigation Status" replace "Logged At" and "Status". The modal is remounted on open via `key`.
Why: One registry drives both the picker and the CSV. Formula injection is exploitable through external submissions, so it was fixed immediately. Fixed column order was chosen over drag-to-reorder to start small.

**Decision: Stat cards and register share one filter helper (October 1, 2026)**
Raised by: Stat cards ignored the appetite, undecided and risk ID filters that the table applied, and `StatsParams.undecided` was declared but never sent.
Chosen: `_apply_risk_filters` (keyword-only arguments) in `app/services/risk.py` is used by both `list_risks` and `get_stats`. The stats route and `getStats` accept and send all 8 filters. The hardcoded `0.75` near-appetite boundary was replaced with `APPETITE_NEAR_RATIO` from `risk_status.py`.
Why: A single helper makes the table and cards unable to drift apart. Using the constant restores the rule that each derived status has one backend definition.

**Decision: Configurable control effectiveness scale, design agreed, build deferred to Phase A to C (October 1, 2026)**
Raised by: Workspaces need to choose a 4-band (25% to 100%) or 5-band (20% to 100%) control effectiveness scale, with custom display labels per level.
Chosen: Option 2, the full build, over a labels-only version. `ce_scale` (4 or 5, default 5) and `ce_labels` (JSONB keyed by level) go on the matrix config table, with their own Settings tab. One backend function, `ce_fraction(level, scale) = level / scale`, replaces every hardcoded `/5`, `*20` and `>= 4`. Labels are display only, and the API accepts the level number only. Agreed rules: (1) moving from 5 to 4 is blocked while any risk is rated 5, and every scale switch shows the count of risks whose residual will be recalculated and requires confirmation; (2) level 0 stays on both scales and "Not assessed" (null) is fixed; (3) "high rating" means `fraction >= 0.75`; (4) import accepts the number or the label, case-insensitive, and rejects out-of-range values; (5) snapshots and past reports are never rewritten. Until Phase B ships, the scale selector stays locked at 5.
Why: Long-term correctness over a quick win. A stored level keeps its number but changes meaning when the scale changes, so residuals must be recalculated, and no exact remap between scales exists. Note: `SMARTRISK_V2_SETUP.md` lines 983 to 987 still describe a 0-100 scale and are stale. Phase A updates that section.

**Decision: How a control effectiveness scale switch is logged (October 2, 2026)**
Raised by: The October 1 design left open whether the bulk recalculation writes history and feed rows.
Chosen: One `risk_history` row per affected risk, tagged by a new `source` column (`user`, `scale_switch`, `import`, `restore`) instead of a marker inside `changed_by`. One workspace-level feed event (`ce_scale_change`). One audit entry (module `Settings`), which also marks the switch date. Only risks rated above 0 are recalculated, because 0 and null give the same residual on both scales. `score_delta`, `movement`, freshness and `level` are not touched, since a switch is not a risk movement or a review.
Why: A self-describing record means no reader has to parse conventions. Per-risk feed rows would flood the operational feed.

**Decision: Snapshots are self-describing across scale switches (October 2, 2026)**
Raised by: Snapshots stored the raw control level, so deltas across a switch compared different units.
Chosen: Daily snapshot entries store `severity`, `ce_scale` and `ce_fraction` next to the raw level. `get_daily_deltas` rebases the earlier residual onto the current scale before subtracting, so every brief consumer sees only real movement, and it adds `scaleChanged`. Monthly snapshots gain `control_strength_pct` (migration 058), and older rows are read as scale 5. Snapshots are never rewritten. The rebase keeps a small read-side copy of the residual formula, because `_score` needs a config object the snapshot does not have.
Why: Attributing a change to methodology is more honest than suppressing deltas, and it keeps rule 5.

**Decision: Concurrency rules for the scale switch (October 2, 2026)**
Raised by: A risk edit during a switch could save a residual calculated on the old scale.
Chosen: The switch locks the matrix config row `FOR UPDATE`. Risk create, update, import and recycle restore read it `FOR SHARE`. `update_risk` reads the config before applying field changes, because autoflush would otherwise lock the risk row first and deadlock against the switch.
Why: Writes wait cleanly for an in-flight switch and then score on the new scale.

**Decision: The scale switch stays locked until Phase C, not Phase B (October 2, 2026)**
Raised by: The October 1 entry said the selector unlocks after Phase B.
Chosen: A backend constant, `CE_SCALE_SWITCH_ENABLED`, enforces the lock and is exposed to the UI. It stays `False` until Phase C is tested on staging.
Why: Until Phase C, the form, import and displays still assumed 5 levels, so a 4-scale workspace would have seen a level-5 option the backend rejects. A UI-only lock could be bypassed by a direct API call.

**Decision: Control effectiveness labels are built and resolved in the backend (October 8, 2026)**
Raised by: Option labels were hardcoded in RiskForm, and the importer sent `Number(label)`, which became null and silently imported as Not assessed.
Chosen: The matrix config response carries `ce_options` (built once from `ce_label`). Import sends the raw text, and `resolve_ce_input` resolves a number or a label, case-insensitively, rejecting out-of-range values. Risk create and update still take the number only. The unused frontend `computeScore` was removed.
Why: Derived labels and scores have one backend definition, per the V2 conventions.

**Decision: Recycle restore rescores and restores every field (October 2, 2026)**
Raised by: Restored risks reused residuals saved at deletion time, and seven fields were dropped. Two of them were never serialized.
Chosen: `restore_item` rescores through `_score` on the current matrix and scale, rejects a rating above the scale with a clear message, and restores every field. `_serialize` adds `linked_decision_at` and `source_submission_id` without changing `RiskResponse`.
Why: A restored risk must be valid under today's configuration. Items already in the bin cannot recover the two missing fields.

**Decision: Unified trend card uses a calendar axis (October 8, 2026)**
Raised by: A workspace with no monthly snapshots showed a single month and lost its earlier incident volume.
Chosen: The axis is the last 6 calendar months. Incident bars come from live incidents for every month. Residual dots come from the month's snapshot, or live data for the current month, otherwise empty. Leading empty months are trimmed. The Baseline badge and trend findings still depend on snapshots only. Rebuilding past residual points from `risk_history` is deferred.
Why: Incident data exists regardless of snapshots. Missed snapshots, as on a sleeping staging instance, should not hide it.

**Decision: Connectors direction recorded as a proposal, not a commitment (October 8, 2026)**
Raised by: The goal of making SmartRisk the intelligence layer over an organisation's existing tools and data.
Chosen: Proposed order: saved import mappings, a KRI model with manual readings, a push API with workspace keys, a durable job runner, then selected pull connectors, then bank-grade options. KRI readings never change risk scores automatically. Metrics are collected, not raw records. A partner explainer PDF was produced, and no build is scheduled.
Why: The first three steps reuse existing patterns and need no customer credentials. Scheduled pulls must wait for a reliable job runner.

---

## Session 27: October 14 to 19, 2026: Unified Product, Report Export, Access Security, Theming

**Decision: AI dashboard brief never names organisations (October 14, 2026)**
Raised by: The Executive Intelligence brief named companies that do not exist.
Chosen: A system prompt rule in `ai_unified.py`: refer only to "the organisation"; the only identifiers allowed are record IDs and category names from the facts.
Why: The facts carry no organisation name, so the model invented one. Forbidding names is safer than passing the real name into every prompt.

**Decision: Report email supports CC, validated on both sides (October 14, 2026)**
Chosen: Up to 5 CC addresses, checked in the frontend and in the backend schema. The To address is removed from CC.
Why: Matches how reports are shared in practice, and the backend check stops oversized or malformed lists.

**Decision: Product is unified only (October 14, 2026)**
Chosen: Every workspace has `["risk","incident"]`. Existing rows updated, column default changed, `DEFAULT_MODULES` changed. The Founder Panel can no longer change modules: the schema accepts only both, and the drawer shows them read-only.
Why: Product decision. Risk and incident are sold together. A 422 rather than silent ignore surfaces any old UI still sending one module.

**Decision: Risk and incident correlation follows the dashboard rules (October 14, 2026)**
Chosen: Coverage counts all incidents ("Across all incidents, ..."). Fewer than 5 incidents is marked indicative. Wording is association only ("linked to", never "caused"). Tables are capped at 15 rows.
Why: One definition across the dashboard and reports, and causal claims are not supported by the data.

**Decision: PowerPoint export alongside PDF (October 14, 2026)**
Chosen: `pptx_report.py` (python-pptx 1.0.2) with its own renderer registry. A test enforces that every PDF renderer has a PPTX renderer. The deck always has a cover. The export route returns a generic file payload.
Why: Board packs are often edited in PowerPoint. The parity test stops the two formats drifting apart.

**Decision: No `from __future__ import annotations` in route files using the rate limiter (October 14, 2026)**
Raised by: `/api/docs` failed with a Pydantic ForwardRef UUID error.
Chosen: Removed the future import from `routes/external.py`.
Why: slowapi's wrapper stops FastAPI resolving string annotations for query parameters.

**Decision: Workspace settings are Owner-only to change (October 16, 2026)**
Raised by: Any member could save settings (including the permission settings), set the PIN or upload a logo.
Chosen: `require_permission("manage_settings")` on save, set PIN and logo upload. Reading stays open because every member needs the brand colors and logo, but recipients and AI policy text are blanked for non-Owners, and permission fields are hidden unless the member can also manage users.
Why: Closes privilege escalation and data redirection. Blank values keep the frontend type shape intact.

**Decision: Logo upload and storage rules (October 16, 2026)**
Chosen: Type detected from file bytes (PNG, JPEG, WebP only, no SVG), 2 MB cap, path `logos/<tenant>/<time>_<random>.<ext>`. `logo_url` must point into the `workspace-logos` bucket. The old logo is deleted only after the new value is saved. An empty `logo_url` means remove.
Why: Browser-supplied type and filename cannot be trusted. SVG can carry script and the PPTX builder skips it anyway. Deleting before save left broken logos after a cancel.

**Decision: Google sign-in fails closed and accounts are joined by verified email (October 16, 2026)**
Chosen: Without `GOOGLE_CLIENT_ID`, Google sign-in is refused. A Google sign-in logs into any existing account with the same verified email.
Why: A missing setting must not switch off a security check. Joining by verified email is accepted because Google proves inbox ownership, the same proof the reset and invite flows rely on.

**Decision: Passwordless accounts can set a password through Forgot password (October 16, 2026)**
Raised by: Google-created accounts could not use email login, and Forgot password silently sent nothing.
Chosen: The reset email goes to every existing account. Accounts without a password get "Set your SmartRisk Pulse password" wording. The login error message (the same for every failure) mentions Continue with Google and Forgot password.
Why: The reset link proves inbox ownership, the same as the invite link (invited members are already ACTIVE). Identical replies keep accounts from being enumerated.

**Decision: Password reset links are single use (October 16, 2026)**
Chosen: The reset token carries the account's `token_version`. `reset_password` rejects a mismatch, and the reset itself increments the version.
Why: No new table is needed, and a used or forwarded link stops working immediately.

**Decision: Brand color validation and readability thresholds (October 16, 2026)**
Chosen: Colors must be 6-digit hex (backend and frontend). Readability is a warning, not a block: primary needs at least 2.5 contrast with white text (the default teal scores 2.55), accent needs 4.5 because it is used as title text. Invalid stored values fall back to the defaults.
Why: The default brand teal fails the strict 4.5 rule, so the floor is set at the default's level. A hard block would stop legitimate brand colors.

**Decision: Workspace colors applied through CSS variables, with deliberate exclusions (October 16, 2026)**
Chosen: Hardcoded in-app teal and navy replaced with `--primary`, `--accent`, `--primary-rgb`, `--accent-rgb`, `--primary-strong` and `--accent-strong` (the last two derived with `color-mix`). Excluded: pages before a workspace is chosen (auth, picker, wizard, PIN, expired), public forms, Help and Frameworks, and colors that carry meaning (success, risk bands, severity, chart legends).
Why: A workspace color should change the whole app shell, but status colors must keep their meaning and pages without a workspace keep the product brand.

**Decision: Accent text turns light in dark mode through `--accent-text` (October 19, 2026)**
Chosen: `--accent-text` equals the accent in light mode and `--text` in dark mode. Only `color:` declarations use it. Backgrounds and borders keep the accent. Boxes that stay light in dark mode (freshness tips, risk preview card) keep navy text.
Why: `--accent` is used for backgrounds too, so changing it in dark mode would turn navy buttons white.

**Decision: Theme is a personal choice; workspace mode is the default (October 16, 2026)**
Chosen: The header switch sets the person's own theme and marks it as chosen (stored on the device). The workspace Mode applies only until a person chooses. "Auto" is resolved in code to light or dark and follows OS changes.
Why: Light or dark is a personal preference, and the workspace setting kept overriding it. The old `[data-theme="auto"]` CSS applied dark component rules on light systems.

**Decision: Last workspace colors cached in the browser (October 16, 2026)**
Chosen: `applyBrandColors` saves the colors under `sr-brand`. `App.tsx` applies them before first draw, and logout clears them.
Why: Removes the flash of default colors on every load. Cached values are validated, so tampering only falls back to defaults.

**Decision: User management guards and backend effective permissions (October 19, 2026)**
Raised by: A member with Manage Users could make themselves Admin, grant themselves Manage Settings, and act on Admins. The last Admin could be demoted. The Users page used a hardcoded permission table that was wrong for Analysts.
Chosen: Nobody changes their own access. Only Admins act on Admins, grant the Admin role, or grant Manage Settings or Manage Users. The last Admin cannot be demoted. Roles and permission keys are validated. The list returns `effective_permissions` (same `_role_permissions` logic as the token), and `GET /users/role-permissions` gives role defaults.
Why: Closes privilege escalation. One permission definition shared by the token and the UI.

**Decision: Restore default colors is a form action, Reset renamed Discard changes (October 16, 2026)**
Chosen: Restore puts teal and navy into the form, and saving applies them. Reset is renamed Discard changes because it only undoes unsaved edits.
Why: Keeps the single rule that nothing changes until Save, and the old label read like a factory reset.

**Decision: The AI brief labels risks by residual band, not inherent level (November 9, 2026)**
Raised by: The brief email flagged risks as High from the inherent score and ignored the controls added.
Chosen: The brief bands each risk from its residual score with `risk_status.band_for_score`, the same function that bands inherent severity in `risk._score`. The stored `Risk.level` stays inherent for the register.
Why: The brief tells readers where attention is needed now, which is the exposure left after controls. One banding function keeps the register, reports and brief from drifting apart.

**Decision: Band membership is decided by position, not by label text (November 9, 2026)**
Raised by: The brief matched the literal words "High" and "Critical", so workspaces that renamed their bands, or used the fifth band, got wrong or zero counts.
Chosen: Elevated means the top 2 bands (`max(band_count - 1, 2)`, the existing `is_elevated` rule) and Critical means the top band. Display text uses the workspace labels. Email badge colours come from a backend `tone` field. Snapshot band crossings compare band positions recomputed from stored residuals.
Why: Band names are user-configurable in the matrix settings. In a 5-band workspace band 3 is not elevated; kept as is pending partner review, with `elevated_min_index` as the single place to change it.

---

## Session 29: November 13 to 14, 2026: Pulse UI Redesign Rollout

**Decision: Pulse UI tokens go into index.css, not a separate stylesheet (November 13, 2026)**
Raised by: The partner's `pulse-tokens.css` redefines `--navy`, `--text` and `--text-secondary` on `:root`.
Chosen: The pl- tokens and components are added to `index.css` as a new section, mapped onto the workspace theme variables.
Why: Loading the file as is would break dark mode and workspace theming. `index.css` stays the single CSS source.

**Decision: The Home greeting sky fade is the only allowed gradient (November 13, 2026)**
Chosen: The Home greeting may use the sky fade from the pack. Solid colors everywhere else.
Why: It is a deliberate part of the Home design, and keeping it as a named exception stops gradients spreading elsewhere.

**Decision: Home takes `/`, the dashboard moves to `/analytics` (November 11 and 13, 2026)**
Chosen: Home is the landing page with next actions. The unified dashboard becomes the Analytics page with five tabs.
Why: Users need a page that tells them what to do first, with the analysis one click away.

**Decision: Treatment words keep their stored values (November 13, 2026)**
Chosen: Treatment stays a per-workspace lookup (`services/lookup.py`). The redesign shows the stored values.
Why: Workspaces already configure their own treatments, and renaming them would change existing data.

**Decision: One incident status line (November 13, 2026)**
Chosen: New, Triaged, Investigating, Remediating, Resolved, Closed. Migration 064 maps Open to Triaged, In Progress to Investigating and Under Review to Remediating.
Why: `review_status` was stored but never read by the backend. One status line removes the second, unused state.

**Decision: Control outcome is one merged list with Held and Not known (November 13, 2026)**
Chosen: The existing outcomes plus Held and Not known.
Why: The pack uses both values. `control_outcome` is not used in backend logic, so merging changes no behaviour.

**Decision: Risks get a title column (November 13, 2026)**
Chosen: Migration 063 adds `risks.title`.
Why: The register and panel show a short title, and there was no column for it.

**Decision: Residual and appetite are shown as whole numbers (November 13, 2026)**
Chosen: The backend rounds half up with `int(v + 0.5)` for display.
Why: Derived values are formatted in the backend, so every surface shows the same number.

**Decision: Recycle bin restore and purge need a manage permission (November 13 to 14, 2026)**
Raised by: Security gap found while building the Incidents step.
Chosen: Restore and purge need `manage_risks` or `manage_incidents`.
Why: Restoring or permanently deleting records must need the same rights as editing them.

**Decision: Incidents keep 3 impact confidence values, and suggested risks are category based (November 13 to 14, 2026)**
Chosen: The 3 existing `impact_confidence` values stay. The suggested linked risk comes from matching categories, with no AI call.
Why: Existing data stays valid, and a rule-based suggestion is predictable and free.

**Decision: Report Builder built as the full pack (November 14, 2026)**
Raised by: User choice between a partial and a full rebuild.
Chosen: Full pack: one screen, three new sections (appetite-breaches, decisions-needed, control-evidence) in PDF and PPTX, and saved drafts.
Why: The user wanted the complete screen in one step.

**Decision: One saved report draft per user per workspace (November 14, 2026)**
Chosen: Migration 065 `report_drafts`, unique on tenant and account, with `GET`, `PUT` and `DELETE /reports/draft`.
Why: A single draft is simple to resume and cannot pile up.

**Decision: Report export, email and template writes need print_reports (November 14, 2026)**
Raised by: Security gap found while building the Report Builder step.
Chosen: Those routes now check `print_reports`.
Why: Exporting and emailing reports must follow the print_reports permission on every route.

---

## Session 30: November 15 to 16, 2026: Partner UI Fixes, Ask Pulse, AI Status

**Decision: PRO is a display label only (November 15, 2026)**
Chosen: The plan value `PAID` is shown as PRO through `planLabel()` in `src/utils/constants.ts`. The stored value is unchanged, with no migration.
Why: Partner request. A label change carries no data risk.

**Decision: The Home greeting names the organisation in bold (November 15, 2026)**
Chosen: "<org>'s risk posture is <status>", from `workspace_settings.organization`, falling back to the workspace name.
Why: Partner request. The fallback means the greeting is never empty.

**Decision: The email address is not shown in the profile menus (November 16, 2026)**
Chosen: The sidebar profile and topbar menu show `first_name`, or "My account".
Why: Partner request.

**Decision: HELP_REPORT_EMAIL defaults to info@smartrisksheets.com in every environment (November 16, 2026)**
Raised by: The Ask Pulse patch sends a weekly help report email.
Chosen: Keep the default in all environments. Tests blank it in `backend/conftest.py`.
Why: Only the partner uses staging, so staging emails are not a problem. Tests never send real email.

**Decision: AI insight status follows the workspace matrix (November 16, 2026)**
Chosen: `risk_status.ai_status` decides Escalate, Monitor, Review and Stable from band position and the matrix's own band minimums. Band names are never matched.
Why: The old rule used fixed thresholds (17 and 10) and the words "Critical" and "High", so it was wrong on other matrix sizes and renamed bands. The default 4-band 5x5 result is unchanged.

**Decision: On 5-band matrices the top two bands escalate (November 16, 2026)**
Raised by: With "top band only", Critical (17 to 20) dropped to Monitor on 5-band workspaces.
Options: Top band only (Extreme), or top two bands (Critical and Extreme).
Chosen: Top two bands. High monitors and Medium reviews. Set in `ai_escalate_index` only.
Why: Critical risks escalated before the change, so the other option would have been a silent downgrade.

**Decision: Ask Pulse keeps action words in searches (November 16, 2026)**
Raised by: The user found that "add" returned nothing and that short questions did not work.
Chosen: add, new, change, edit, update and set are search terms with synonyms, not filler.
Why: The action is often the whole question, and it lifts the right entry above general ones.

**Decision: Changes are delivered as patches only (November 16, 2026)**
Chosen: Claude builds patches on staging and does not commit or push. The user applies, tests and pushes.
Why: User rule. The user keeps control of what reaches staging.

---

## Session 31: November 16 to 17, 2026: Analytics Paging, Risk Evidence, Workspace Clock, Public Incident Form

**Decision: Analytics tables page at 10 rows (November 16, 2026)**
Raised by: Partner. Correlation tables and the Activity feed grew without limit.
Chosen: One `usePaged` hook and a `Pager` with the Risk Register's wording, 10 rows per page.
Why: One paging rule for every table, matching the register.

**Decision: Open lists are drawn by the app (November 16, 2026)**
Raised by: Partner. Open dropdown lists showed the system font.
Chosen: `components/ui/PickList.tsx`, a searchable list drawn by the app, for incident Related risk and Owner.
Why: A native select's open list is drawn by the browser in a popup that cannot load Inter. CSS cannot fix that.

**Decision: Incident owner comes from Taxonomy only (November 16, 2026)**
Chosen: Owner is picked from "Dept/Risk Owner". Removing an owner is blocked while active risks or incidents use it, and `patch_lookups` enforces this (422).
Why: It matches the risk form, and a browser-only check could be bypassed through the API.

**Decision: Evidenced needs a document on file (November 16, 2026)**
Raised by: Partner asked for evidence upload tied to the Unevidenced flag.
Options: Keep the test date and source rule, or also require an uploaded document.
Chosen (user): Evidenced means tested within 12 months, an independent source and a document attached. Changed only in `risk_status.is_evidenced`.
Why: An auditor can see the evidence. Existing evidenced controls show as Unevidenced until a file is attached.

**Decision: How evidence documents are stored (November 16, 2026)**
Chosen: One document per risk in the private Supabase bucket `risk-evidence`, uploaded through the backend with the service key. PDF, PNG, JPEG or WebP up to 10 MB, checked by content. Upload and remove need `manage_risks`. Preview uses 60-second signed links for every risk-module member. The file stays through the recycle bin and is deleted on permanent delete or purge.
Why: The same pattern as the logo decision of August 7. Auditors without edit rights can view, and no public URLs exist.

**Decision: The Home greeting follows the workspace time zone (November 17, 2026)**
Raised by: Partner. At 3:13 AM Chicago time Home said "Good evening", because it used the device clock and treated 00:00 to 04:59 as evening.
Options: Device clock with fixed bands, or the workspace time zone computed in the backend.
Chosen (user): Morning 00:00 to 11:59, afternoon 12:00 to 16:59, evening 17:00 to 23:59, in the Settings time zone, from `services/clock.py`. `GET /home` returns `day_part` and `local_date`, and the brief email greeting uses the same function.
Why: The rule that derived values are computed in the backend by one function. Demos show the workspace's time.

**Decision: Past-only dates cannot be in the future (November 17, 2026)**
Raised by: User. A last tested date in the future makes no sense.
Chosen: Date logged, last tested, incident date reported and date it happened, and both public incident dates are blocked on screen and rejected by the backend. The backend compares against the latest calendar date anywhere on Earth (UTC+14). Target dates and link expiry stay future-allowed.
Why: UTC+14 never rejects a genuine "today" from any time zone and still stops real future dates. Existing rows with a future date must be fixed on their next edit.

**Decision: The department link sends incidents to the incident form (November 17, 2026)**
Raised by: User, after considering one merged form.
Options: Merge the risk and incident forms, redirect automatically, or show a button.
Chosen (user): No merge. "Something that already happened" keeps the warning banner, hides the risk questions and shows an "Open the incident form" button. The path comes from the backend and is hidden when the incident module is off.
Why: The department link carries a label, a department and an expiry that the incident form does not need. A button lets a mis-click be undone.

**Decision: The public incident form uses workspace severity levels (November 17, 2026)**
Raised by: The partner's mockup hardcoded Critical, High, Medium and Low, and the old form hardcoded a different list.
Chosen: New read-only `GET /external/severity/{id}`. A submit with any other severity is rejected.
Why: The incident register uses the workspace's levels, so a public report must match them.

**Decision: Public incident form fields follow stored values (November 17, 2026)**
Chosen: "How sure is that figure?" keeps the 3 stored values (Unknown, Estimated, Confirmed), because the mockup's "Low, a rough guess" has nowhere to be stored. The incident date and time are stored the way the internal form stores them (the time as entered, marked UTC). The mockup's "New" badges and sample values are not shipped.
Why: Both forms must store data the same way, and no value is shown that has no source.

**Decision: No fixed subtitle on public form headers (November 17, 2026)**
Raised by: Partner. "Risk & Compliance" was hardcoded under the workspace name on the public forms.
Chosen: The department link shows its department (e.g. Finance). The incident form shows only the workspace name.
Why: Every line on a public page must come from real data. The department is already sent with the link.

## Session 32: November 21, 2026: Workspace Brand Colors in Reports and the App

**Decision: One backend brand palette for the app, PDF and PPTX (November 21, 2026)**
Raised by: User. Reports were always SmartRisk Navy and Teal, whatever colors the workspace chose in Settings.
Options: Read the two hex values separately in each surface, or derive every brand color in one backend function.
Chosen: `resolve_palette` in `services/brand.py` derives fills, text on fills, readable text shades, a deep accent for panels and a second chart color. The settings response returns it, and the reports receive it per export. Band, severity and RAG colors are not part of it.
Why: Derived values are computed once in the backend (V2 convention). One function keeps the app, the PDF and the PPTX in step.

**Decision: Reports always use the workspace colors (November 21, 2026)**
Options: Always on, or an on/off switch in report settings.
Chosen (user): Always on, no switch.
Why: The colors are already a deliberate workspace setting, and a switch adds state with no clear need.

**Decision: The report email header stays SmartRisk branded (November 21, 2026)**
Chosen (user): Only the attached PDF uses the workspace colors. The email body and header in `services/email.py` are unchanged.
Why: The email comes from SmartRisk, and its header is the product's own brand.

**Decision: Light brand colors are handled by derived text colors (November 21, 2026)**
Raised by: Claude. The backend accepts any 6-digit hex, and Settings only warns about low contrast.
Options: Block light colors on save, or derive readable text colors.
Chosen: Keep the chosen fill. Text on it switches to ink when white does not reach the floor (2.5 primary, 4.5 accent). Brand color used as text is darkened until it reaches the floor. Panels with several light text shades use `accent_deep` (7:1).
Why: Existing workspaces keep their colors and nothing breaks for them. The default Teal and Navy pass every floor, so the default look does not change.

**Decision: Claude committed and pushed Session 32 to staging (November 21, 2026)**
Chosen (user): The user asked Claude to push both patches and the tracking files to staging in this session. The November 16 rule (patches only, Claude does not commit or push) still holds by default.

**Status:** Complete

---

## Session 33: November 27, 2026: Onboarding Redesign

**Decision: Partner screens are built with SmartRisk's own rules (November 27, 2026)**
Raised by: Claude, reviewing Eddu's 7 onboarding screens against staging 7d97d38.
Chosen (user): Keep SrLogo, not the mock logo. Band 4 stays Critical, not Extreme. Band colours come from the workspace matrix config. Mockup sample values are not used. Gradients in the partner's redesign screens are allowed as designed.
Why: The product's logo, band names and colours are already decided, and the screens are a layout, not a data source.

**Decision: Setup saves a server draft; the workspace is still created at Finish (November 27, 2026)**
Raised by: Claude. The mock saves after each step, which conflicts with the 2026-08-23 atomic submit.
Options: Create the workspace at step 1 and fill it in later, keep everything in the browser, or save a draft on the server.
Chosen (user): One `onboarding_drafts` row per account, saved at each step, resumed on any device, purged after 30 days. Finish creates the workspace, categories and thresholds in one transaction and deletes the draft.
Why: Resume works on any device without half-made workspaces, and the atomic submit decision stands.

**Decision: Setup status comes from the backend (November 27, 2026)**
Chosen (user): `home.build_setup` returns the steps and one percent for the whole workspace. Admin-only steps show to others with an admin note. The matrix step is done once non-blank categories are saved. The label is "Setup status". GetStartedDrawer is removed.
Why: Derived values are computed in the backend (V2 convention), and every member sees the same number.

**Decision: First and last name on accounts (November 27, 2026)**
Options: Keep one name and split it for greetings, or store first and last name.
Chosen (user): Migration 072 adds both, backfilled from `name`, which is kept and written with them through `services/account_name.py`. Last name is required at sign-up. Home and the Risk Brief greet by first name.
Why: Splitting one name guesses wrong for names like "Mary Jane".

**Decision: Appetite changes are audited (November 27, 2026)**
Chosen (user): Set, change and delete each write an Audit Log row with the old and new value.
Why: Appetite is a board-level setting, and it had no trail.

**Decision: Sector list and suggested appetite (November 27, 2026)**
Raised by: Eddu. His first reply said the mock numbers were not recommendations; his later answers and PDF guide replaced that.
Chosen (Eddu, confirmed by user): 10 sectors (Banking, Microfinance, Asset management, Other Financial Services, Oil & gas, Manufacturing, Technology, Government, Energy, Other). Finance moves to Other Financial Services; Healthcare is removed as not a target market. Picking a sector pre-fills its suggested categories, and step 3 starts at SmartRisk's suggested thresholds, labelled "SmartRisk suggested thresholds. Set in line with your board-approved risk appetite." The guide PDF is linked in setup and in Settings.
Why: The figures come from SmartRisk's own experience on the default 5 x 5 matrix. They are starting points for the board to approve, not regulatory limits.

**Decision: My profile and photos (November 27, 2026)**
Chosen (user): A My profile page for first and last name and a photo; email is read-only. Photos go in the existing `workspace-logos` bucket under `avatars/`, so no new bucket is needed, and the orphan sweep keeps them. Photos are never used in reports.
Why: One upload path and no Supabase setup step.

**Decision: Join by email domain (November 27, 2026)**
Options: Who approves, whether it is on by default, and which domains count.
Chosen (user, on Claude's recommendation): Admins approve; off until an Admin switches it on; it uses the Admin's own sign-in domain; personal email domains are never allowed; approval gives Analyst or Manager, never Admin; the user limit applies. No emails yet.
Why: Sign-up does not verify email ownership, so Admin approval is the control.

**Decision: Fixes to applied patches go on top, and new tables lock down RLS (November 27, 2026)**
Raised by: User, after applying batch 3 before the RLS fix.
Chosen (user): A fix to a patch already applied is a new patch on top (074 for onboarding_drafts RLS). Every new table's SQL turns RLS on and revokes anon and authenticated.
Why: The user's tree must never differ from what a delivered patch says, and the anon key is public.

**Status:** Complete

---

**Decision: Score cards explain their parts, and Open incident load becomes Overdue incidents (November 30, 2026)**
Raised by: Partner Eddu's note of 29 November 2026. Health 59 showed At Risk with "cannot rise above At Risk", and Pressure rows did not match what the parts measure.
Chosen: Formulas unchanged. The backend returns each part's contribution and detail, the cap note ("The score of 59 is not changed"), the backlog split, a few-incidents note and a missing-data note. "Open incident load" is renamed "Overdue incidents" and "Past target date" on the card is "Risks past target date". Controls evidenced and Top owner are shown as not counted in the score.
Why: The numbers were right but the labels described something else. Derived text stays in the backend so every surface says the same thing.

**Decision: Tracking files go with every push (November 30, 2026)**
Raised by: User, after 1ced9b7 and 7b4ecfd went to staging without tracking updates.
Chosen (user): Whenever the user says to push, the tracking files are updated in the same push.
Why: The next session reads only staging, so the tracking files must match the code there.

**Decision: User limit per workspace lowered to 5 (November 30, 2026)**
Raised by: User.
Options: Lower only new workspaces, or also move existing workspaces still on 25.
Chosen (user): 5 for new workspaces and for existing ones still on 25, after the user confirmed none has more than 5 active members. Limits set per workspace in the admin panel are kept. The limit comes from `MAX_USERS` in `core/config.py` and `utils/constants.ts`, with the `tenants.max_users` default matching (migration 077).
Why: The limit is stored per workspace, so only a migration changes it for workspaces already created.

**Decision: Owner response loop scope and owner emails (December 1, 2026)**
Raised by: Partner Eddu's brief "AI Insights approval and closing the loop with risk owners" (29 November 2026). The user chose to build Feature 2 only and accepted three defaults on a decision card.
Options: Owner emails as a new owners table, as a JSONB map beside the existing names, or stamped on every risk and incident. Incident emails as a new column or from the owner list.
Chosen: A JSONB map `lookups.risk_owner_emails` beside `lookups.risk_owner`, edited in Settings under the owner list, backfilled from risks.owner_email (migration 078). The 15 files that read owner names are unchanged. Emails are resolved at send time by one function, so a corrected email reaches every open item. Escalate and appetite breach are one trigger, Control stale is out of v1, and Resend moves to Pro before go-live because the free plan caps all workspaces together at 100 emails a day.
Why: Smallest change that gives every owner an email, with one source of truth and no copies to drift.

**Decision: Owner loop triggers and send queue (December 1, 2026)**
Raised by: Owner loop batch 2.
Options: Send the owner email inside the save, or queue it and send after commit.
Chosen: Queue. Each trigger adds an owner_requests row (unique per record, trigger and event key such as the target date), and job_owner_loop_send emails queued rows every 2 minutes, retrying up to 5 times before marking the owner unreachable. Escalation (matrix escalate band or over appetite) and high severity fire only on the save that crosses the line, with a 7-day cool-down. Action due and resolution overdue come from a daily scan at 06:30 UTC on each workspace's local date. Bulk import does not fire. The email holds the reference, title, rating, due date and one Respond button, never the description.
Why: An email that leaves before the save commits cannot be taken back, and a unique row per event makes duplicate emails impossible even when two saves race.

**Decision: Owner responses and risk team review (December 1, 2026)**
Raised by: Owner loop batch 3.
Options: Apply every owner answer to the record at once, or hold the answers that change the plan, status or owner for the risk team.
Chosen: Accept the action, acknowledge and progress updates apply at once. Proposed actions, already done, resolved and not mine wait on the Owner Follow-up page until approved; rejecting leaves the record unchanged. Links work once, expire after 14 days, and answer 410 when unavailable. Evidence is a link only. Dates are checked against the workspace's own today.
Why: An owner outside the team should not close a risk or move ownership alone, while simple confirmations should not create review work. Single-use hashed links limit what a forwarded email can do.

**Decision: Owner reminders and the daily summary (December 1, 2026)**
Raised by: Owner loop batch 4.
Options: For combining alerts, send each at once, send the first at once and the rest at 5 PM, or one summary at 8 AM workspace time. For the reminder link, rotate the link (the first stops working), store raw tokens, or keep a second hash.
Chosen: One summary per owner at 8 AM workspace time on working days, High and Critical incidents at once (user's choice on the decision card). Reminders after 3 working days (1 for High and Critical incidents), then the Awaiting owner list after the same again. The reminder link is new and the first link's hash is kept, so either link works until the owner answers.
Why: Owners get one predictable email a day as the brief asks, urgent incidents are not delayed, raw tokens are never stored, and an owner who opens the first email late is not turned away.

**Decision: Owner email bounces and the plan-ended pause (December 1, 2026)**
Raised by: Owner loop batch 5.
Options: For bounces, poll Resend for each email's status, or receive Resend's webhook. For checking the webhook, add the `svix` package, upgrade `resend` to a version with a helper, or check the signature by hand. For an ended plan, pause links and reminders until renewal, or keep accepting answers that nobody can see.
Chosen: Resend's webhook, signature checked by hand (HMAC-SHA256 over id, timestamp and raw body, 5-minute window, constant-time compare), tested against Svix's published example. A permanent bounce, a complaint or a suppressed address blocks that address in that workspace, and its open and queued requests move to Awaiting owner. Entering the address again on the owner list unblocks it. Plan ended: pause until renewal (user's choice on the decision card).
Why: The webhook is free on Resend's plan and reports within seconds, polling would spend the shared 100-a-day API budget. The check is about 20 lines with no new dependency to pin or audit. Pausing matches the rule that an ended workspace is locked, so no answer sits unseen.

**Decision: How the risk team learns an owner answered (December 1, 2026)**
Raised by: Owner loop batch 6 (user question: "after a risk owner responds, what then?").
Options: An email to the risk team for each answer, a bell in the app, or both.
Chosen: In the app only (user's choice on the decision card). A bell in the top bar shows answers that arrived since that user last opened it (stored per user in `notification_prefs.owner_answers_seen_at`, migration 083; a user who never opened it sees the last 14 days as new). Owner Follow-up in the sidebar shows how many answers wait for review, and Home shows the same as a line. Each person sees only the record types they may manage. The bell checks again every minute while the page is open.
Why: Answers that need a decision are already listed in the app, and a per-answer email would add noise to the shared 100-a-day Resend budget. A per-user seen time means one person opening the bell does not hide new answers from colleagues.

**Decision: AI uses the workspace currency (December 2, 2026)**
Raised by: Partner feedback (incident AI analysis showed $ in a naira workspace).
Options: Format money in each AI prompt's facts, or give every prompt one currency rule from the workspace setting.
Chosen: One helper, `services/settings.ai_system`, adds the workspace currency rule and the workspace policy to every AI system prompt. The executive insight now also gets the workspace policy.
Why: One place means a new AI surface cannot forget the currency, and the model is told never to use $ or convert.

**Decision: Rename Owner Follow-up to Follow-ups (December 2, 2026)**
Raised by: Partner feedback; the user confirmed it is a rename only.
Options: Rename the label only, or also the route and Settings tab.
Chosen: Sidebar label, page title and help entry only. The `/owner-follow-up` route stays so links in emails and the bell keep working; the Settings tab still reads Owner Follow-up because it configures owner emails.
Why: A label change carries no risk to existing links.

## Session 37: December 8, 2026: Partner Email Redesign

**Decision: Email header branding (December 8, 2026)**
Raised by: Partner's 18 email designs, which put the SmartRisk logo in every header with the workspace name as a badge.
Options: SmartRisk logo with a workspace badge (as designed), or the workspace logo and name with SmartRisk only in the footer.
Chosen: Workspace logo and name for workspace emails (user's choice on the decision card); the first letter on teal when no logo is set. Password reset and set, trial ended, payment receipt and the internal emails stay SmartRisk-branded. The report email now follows the workspace rule (the 2026-11-21 note kept it SmartRisk-branded).
Why: The reader knows the workspace, not SmartRisk; account and billing emails are from SmartRisk itself.

**Decision: A reference for public form submissions (December 8, 2026)**
Raised by: Design 01 shows a short reference; public submissions only had a UUID.
Options: Show the UUID, show no reference, or add an EXT-YYYY-NNNN reference with a migration.
Chosen: Migration 084 adds `external_submissions.reference`, backfilled per workspace in date order, unique per workspace, numbered by `id_counters` scope `external` (one sequence across years like SUB references, year in workspace time).
Why: A submitter can quote a short number to the risk team; the counter cannot hand out the same number twice.

**Decision: "Submit again" instead of "Update my submission" (December 8, 2026)**
Raised by: Design 03 had an "Update my submission" button; public submissions have no edit page or submitter login.
Options: Build an edit link with a token, or link to the same public form.
Chosen: "Submit again" opens the same public form for the workspace.
Why: No new public write path to secure; the reviewer sees the new submission in the same queue.

**Decision: Only real figures in summary emails (December 8, 2026)**
Raised by: Designs 17 and 18 show sample figures (health 59, posture, bullets).
Chosen: The report email shows executive-dashboard KPIs when present, else only the block figures present, posture cells only when present, and bullets from AI, the dashboard or derived. The brief tiles come from the payload. Links use FRONTEND_URL; the brief button had a fixed `app.smartrisksheets.com`.
Why: An email must never show a number the workspace does not have.

---

## Session 38: December 12, 2026: Report Builder Residual Rating

**Decision: Reports rate controlled risks on their residual band (December 12, 2026)**
Raised by: Partner (WhatsApp). The report summary said "7 risks are rated High or Critical" while those 7 had controls applied and residuals of 3 to 6, within or near appetite.
Options: Keep the inherent band on reports; switch to the residual band for every risk; residual band only where controls are applied, inherent otherwise.
Chosen: `risk_status.rated_band`: control effectiveness above 0 and a residual on file gives the residual's band on the workspace matrix; otherwise the stored inherent band. The report loader applies it once, so every block, the PDF, the PPTX and the AI facts follow. The inherent band stays on each report row for context.
Why: A risk with working controls is not a priority on its before-controls score. Without a control rating, residual equals inherent, so the fallback changes nothing for unrated risks and keeps the stored band exactly.

**Decision: Dashboard and snapshots use the same rating (December 12, 2026)**
Raised by: Claude while building the report fix. Stored monthly snapshots counted elevated risks on the inherent band, so the report's High Risks arrow would show a false drop.
Options: Switch snapshots and the dashboard KPI to the rated band; keep them inherent and hide the report arrow.
Chosen: The user chose to switch. `snapshot.count_rated_elevated` feeds the dashboard KPI and new snapshots. Migration 085 adds `snapshots_monthly.high_risk_basis` ('inherent' on old rows, 'rated' on new), and deltas compare only rows on the same rule.
Why: One rating everywhere, so the report and the dashboard never disagree on how many risks are high. Old snapshots cannot be recounted, so they are marked rather than compared.

---

## Session 39: December 13, 2026: Loading Screen and Pulse Use Notice

**Decision: One-time Pulse use notice per account (December 13, 2026)**
Raised by: Partner build notes (Chinedu, checked against staging 07df63c) with mockups 01 to 03.
Chosen: GET /me returns notice_version, notice_accepted_at, notice_browser, current_notice_version and notice_required. POST /me/notice records the current version with server time and the browser (user agent cut to 512), answers 409 for any other version, changes nothing when the version is already accepted (row lock, so two tabs never write two rows) and writes NOTICE_ACCEPTED / Account to the active workspace from the signed token. The frontend gate (RequireNotice) sends every signed-in account to /notice until accepted; public /external, /submit and /respond pages are never gated. The audit action and module follow the existing uppercase and capitalised values, not the lowercase ones in the notes.
Why: One record per account and one version constant, so a change of wording asks everyone once and a typo fix asks no one. The gate is frontend only, as the notes specify; the API does not refuse other calls.

**Decision: New sign-ups accept before setup (December 13, 2026)**
Raised by: Claude. The notes want the notice before Step 1 but the Audit Log needs a workspace, which a new account does not have yet.
Options: A) notice before Step 1, audit row written when the first workspace is created; B) notice only once a workspace exists.
Chosen: A (user). onboarding.create_workspace adds the row, with the original accepted time, when the account had no active workspace and has accepted. An account that accepts with no workspace and later only joins by invite gets no audit row; the profile fields still record it.
Why: Matches the partner's test list and keeps the audit trail in the workspace the person creates.

**Decision: Loading screen gradients allowed (December 13, 2026)**
Raised by: Claude. The partner's splash uses a navy radial fade and a teal fading bar, against the no-gradient rule.
Options: Solid navy and a solid bar; keep the gradients as a named exception.
Chosen: Keep them (user). Second named exception after the Home greeting sky fade; nowhere else.
Why: The partner designed it this way and it shows only while the app starts.

---

## Session 40: December 14, 2026: Loading Screen Once, Until Home Loads

**Decision: Loading screen after sign-in, until Home has loaded (December 14, 2026)**
Raised by: User, after testing Session 39 (the screen showed at app open, before sign-in, and hid after the session check or 10 s).
Chosen (user): Sign in, notice if not accepted, then the loading screen until the first page is ready (Home's data or error; any other page when it opens), shown once per page load and never on the sign-in page or other ungated pages. The 10 s cut-off is removed; after 8 s it says the network may be slow, and while offline it says there is no network. A reload by an account that accepted the notice shows it at once (browser key sr-notice-ok); after a version bump that account sees it once before the notice.
Why: The user wants the screen to cover the real wait for Home and to explain a slow or missing connection instead of guessing a time.

**Decision: Sign-out does not wait on the network (December 14, 2026)**
Raised by: User. Signing out on 3G left a blank screen for a long time.
Options: Navigate inside the app without a reload; keep the full reload but stop waiting and show feedback.
Chosen: Keep the full reload so no signed-out account's data stays in memory; send the logout call with keepalive (it still revokes the refresh token), cover the page with "Signing you out" at once, and draw a spinner from index.html until the app code runs.
Why: Instant feedback on any network without weakening sign-out.

**Decision: Split pages out of the main file and prefetch likely pages (December 14, 2026)**
Raised by: User. The first Analytics click on 3G was slow; one 264 KB gzipped main file held every page plus xlsx.
Options: Leave as is (pages cache after the first visit); lazy-load pages only; lazy-load pages and xlsx plus prefetch likely pages after the first screen.
Chosen (user approved): Lazy-load every page except Home and sign-in, load xlsx only on import, prefetch likely pages one at a time when idle, by module and permission, skipped on Data Saver or 2G. Main file budget 200 KB gzipped (CHECKS F19).
Why: Faster sign-in page and first clicks on slow networks without spending data for users who limit it.

**Decision: Nav clicks show feedback at once (December 14, 2026)**
Raised by: User. On 3G, clicking Users changed the URL but the old page stayed for 1 to 2 s, inviting repeat clicks.
Options: Keep transitions and add a separate pending bar (BrowserRouter exposes no pending state); turn transitions off so the existing page spinner shows.
Chosen: Turn transitions off, and draw already downloaded pages directly so they never flash the spinner.
Why: Immediate, familiar feedback with one setting and no new UI.

**Decision: One visible loading state for every page (December 14, 2026)**
Raised by: User. Pages showed a blank area while loading (the white spinner was invisible on light pages).
Options: Recolour the old spinner only; a shared PageLoader with label and network messages.
Chosen: Shared PageLoader in teal with "Loading page", the slow (8 s) and offline messages used by the app loading screen.
Why: Users always see that something is happening and why it may be slow, with one component to maintain.

**Decision: Guided empty states for new workspaces (December 14, 2026)**
Raised by: User. A fresh account showed one-line "No ... yet" messages that did not tell users what to do.
Options: Guided empty states; guided states plus recurring page tips; leave as is.
Chosen (user, after mockups): Guided empty states on Risk Register, Incidents, Analytics, Report Builder and Users, shown only while the workspace has no data for that page.
Why: Direction exactly when users need it, no backend change, and it disappears on its own.

**Decision: Help cards stay on screen (December 14, 2026)**
Raised by: User. A Help card opened from a link near the bottom of the screen ran off the page.
Chosen: Place below the button when it fits, else above, else pinned to the bottom edge with inner scrolling. Applies to every Help "?" in the app.
Why: The card is always readable without changing how Help works.

**Decision: Minimum loading screen time 4.5 s (December 14, 2026)**
Raised by: Partner, through the user. He wants the loading animation shown long enough by default.
Options: Close as soon as Home is ready (previous, min 500 ms); hold for a fixed minimum.
Chosen (user): Hold the first screen for at least 4.5 s, one full cycle of the three messages; slower loads still wait for the data. Other closes (sign-in, notice, errors) stay near-instant. The tagline changes from "risk picture" to "risk posture".
Why: Partner's brand preference; the user accepted the extra wait after discussing it.

**Decision: Email briefings and Follow-up join Setup status (December 15, 2026)**
Raised by: Partner, through the user, from the What's left panel.
Options: Add the two steps after inviting risk owners; leave setup at 6 steps.
Chosen: Two new steps for every workspace. Email briefings is done when the daily brief is switched on and has at least one recipient, the same rule the scheduler sends on (brief.brief_set_up). Follow-up is done when at least one Dept/Risk Owner on the list has a saved email (lookup.saved_owner_emails), because the owner loop cannot email anyone without one. The Home "Invite people" button is renamed "Invite Team".
Why: Both features need an admin to set them up before they do anything, so they belong in the list that guides setup. Workspaces already at 100% see Setup status again until these two are done.
