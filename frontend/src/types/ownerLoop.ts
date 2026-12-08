// src/types/ownerLoop.ts

export interface OwnerLoopTrigger {
  key: string;
  record_type: 'risk' | 'incident';
  label: string;
  description: string;
  enabled: boolean;
}

export interface OwnerLoopSettings {
  triggers: OwnerLoopTrigger[];
}

export interface OwnerLoopSettingsPatch {
  triggers: Record<string, boolean>;
}

// ── Public response page (/respond/:token) ──────────────────────────────────

export type RespondFieldType = 'date' | 'text' | 'textarea' | 'url' | 'select' | 'money';

export interface RespondField {
  key: string;
  label: string;
  type: RespondFieldType;
  required: boolean;
  options: string[] | null;
  help: string | null;
}

export interface RespondAnswer {
  key: string;
  label: string;
  help: string;
  fields: RespondField[];
}

export interface RespondView {
  workspace: string;
  logo_url: string | null;   // workspace logo from Settings
  record_type: 'risk' | 'incident';
  ref: string;
  title: string;
  rating: string;
  due: string;
  reason: string;
  owner_name: string;
  expires_at: string;
  today: string;          // workspace date (ISO), earliest date the owner may pick
  answers: RespondAnswer[];
}

export interface RespondResult {
  message: string;
  needs_review: boolean;
}

// ── Risk team review (/owner-follow-up) ─────────────────────────────────────

export type OwnerReviewStatus = 'pending' | 'approved' | 'rejected';

export interface OwnerResponseItem {
  id: string;
  record_type: 'risk' | 'incident';
  record_id: string;
  title: string;
  trigger_label: string;
  owner_name: string;
  answer: string;
  answer_label: string;
  details: Record<string, string>;
  responder_name: string;
  responder_email: string | null;
  responded_at: string | null;
  review_status: OwnerReviewStatus | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_note: string | null;
  suggested_owner: string | null;
}

export interface OwnerReviewDecision {
  note?: string;
  new_owner?: string;
}

// Status pill class per review state. "Recorded" answers needed no review.
export const OWNER_REVIEW_PILL: Record<OwnerReviewStatus | 'none', { cls: string; label: string }> = {
  pending:  { cls: 'triage-pending',  label: 'Needs review' },
  approved: { cls: 'triage-accepted', label: 'Approved' },
  rejected: { cls: 'triage-closed',   label: 'Rejected' },
  none:     { cls: 'triage-merged',   label: 'Recorded' },
};

// ── Awaiting owner (risk team list) ─────────────────────────────────────────

export type OwnerAwaitingStatus = 'awaiting' | 'unreachable' | 'no_owner';

export interface OwnerAwaitingItem {
  id: string;
  record_type: 'risk' | 'incident';
  record_id: string;
  title: string;
  trigger_label: string;
  owner_name: string;
  status: OwnerAwaitingStatus;
  status_label: string;
  raised_at: string | null;
  sent_at: string | null;
  reminded_at: string | null;
  awaiting_at: string | null;
}

export const OWNER_AWAITING_PILL: Record<OwnerAwaitingStatus, string> = {
  awaiting:    'triage-pending',
  unreachable: 'triage-draft',
  no_owner:    'triage-closed',
};

export type OwnerFollowUpTab = 'review' | 'all' | 'awaiting';
export const OWNER_FOLLOWUP_TABS: { id: OwnerFollowUpTab; label: string }[] = [
  { id: 'review',   label: 'Needs review' },
  { id: 'all',      label: 'All answers' },
  { id: 'awaiting', label: 'Awaiting owner' },
];

// ── Owner answer bell (top bar) ──────────────────────────────────────────────

export interface OwnerBellItem {
  id: string;
  record_type: 'risk' | 'incident';
  record_id: string;
  title: string;
  owner_name: string;
  answer_label: string;
  responded_at: string;
  needs_review: boolean;
  unread: boolean;
}

export interface OwnerBell {
  unread: number;
  needs_review: number;
  items: OwnerBellItem[];
}

export const OWNER_BELL_KEY = ['owner-loop', 'bell'] as const;
export const OWNER_BELL_POLL_MS = 60_000;

// ── Owner answers waiting for review, on a record's side panel ─────────────

export interface OwnerPendingAnswer {
  id: string;
  answer: string;
  answer_label: string;
  owner_name: string;
  responder_name: string;
  responded_at: string | null;
  details: Record<string, string>;
}

// ── Adding an owner's email from Awaiting owner ────────────────────────────

export interface OwnerEmailFixResult {
  owner: string;
  email: string;
  resent: number;
  paused: boolean;
}
