// src/types/risk.ts

import type { OwnerPendingAnswer } from './ownerLoop';

export type RiskLevel = string; // display label set by workspace matrix config
export type RiskTreatment  = 'Mitigate' | 'Transfer' | 'Accept' | 'Avoid';
export type RiskMovement   = 'Increasing' | 'Improving' | 'Stable';
export type RiskFreshness  = 'Fresh' | 'Aging' | 'Stale' | 'Unevidenced';
export type MitigationStatus = 'Open' | 'In Progress' | 'Closed' | 'Accepted';

export interface RiskQuota {
  current: number;
  limit:   number;
  pct:     number;
  warn:    boolean;
  full:    boolean;
}

export interface Risk {
  id:                   string;
  tenant_id:            string;
  title:                string | null;
  display_title:        string;
  category:             string | null;
  description:          string | null;
  primary_impact:       string | null;
  owner:                string | null;
  owner_email:          string | null;
  logged_at:            string | null;
  likelihood:           number | null;
  impact_score:         number | null;
  severity:             number | null;
  level:                string | null;
  level_index:          number | null;
  is_elevated:          boolean;
  treatment:            RiskTreatment | null;
  controls:             string | null;
  control_effectiveness: number | null;
  residual:             number | null;
  overall_rating:       number | null;
  mitigation_plan:      string | null;
  comments:             string | null;
  ai_insight:           string | null;
  score_delta:          number;
  movement:             RiskMovement | null;
  freshness:            RiskFreshness | null;
  target_date:          string | null;
  mitigation_status:    MitigationStatus | null;
  last_reviewed_at:     string | null;
  control_last_tested:      string | null;
  control_freshness:        RiskFreshness;
  control_assertion_source: string | null;
  root_cause:               string | null;
  financial_exposure:       string | null;
  linked_decision:          string | null;
  control_test_result:  string | null;
  appetite_status:      'within' | 'near' | 'exceeds' | null;
  is_undecided:         boolean;
  is_past_target:       boolean;
  // Evidence document (migration 066). has_evidence comes from the backend.
  has_evidence:         boolean;
  evidence_name:        string | null;
  evidence_mime:        string | null;
  evidence_size:        number | null;
  evidence_uploaded_at: string | null;
  evidence_uploaded_by: string | null;
  source:               string;
  created_at:           string;
  updated_at:           string;
}

export interface RiskCreate {
  title?:                string | null;
  category:              string;
  description:           string;
  owner:                 string;
  treatment:             RiskTreatment;
  likelihood:            number;
  impact_score:          number;
  // Nullable fields send null when cleared. undefined means "leave unchanged",
  // null means "clear this value". The backend's exclude_unset=True depends on
  // the distinction, so it must survive in the type.
  primary_impact?:       string | null;
  controls?:             string | null;
  control_effectiveness?: number | null;
  mitigation_plan?:      string | null;
  comments?:             string | null;
  owner_email?:          string | null;
  target_date?:          string | null;
  mitigation_status?:    MitigationStatus;
  logged_at?:            string;
  control_last_tested?:      string | null;
  control_test_result?:      string | null;
  root_cause?:               string | null;
  financial_exposure?:       string | null;
  linked_decision?:          string | null;
  control_assertion_source?: string | null;
}

export type RiskUpdate = Partial<RiskCreate>;

export interface RiskListMeta {
  total:     number;
  page:      number;
  page_size: number;
  quota:     RiskQuota;
}

export interface BulkImportRow {
  title?:                string;
  category:              string;
  description:           string;
  owner:                 string;
  treatment:             RiskTreatment;
  likelihood:            number;
  impact_score:          number;
  primary_impact?:       string;
  controls?:             string;
  control_effectiveness?: number | string;
  mitigation_plan?:      string;
  comments?:             string;
  logged_at?:            string;
  owner_email?:              string;
  target_date?:              string;
  mitigation_status?:        string;
  control_last_tested?:      string;
  control_test_result?:      string;
  control_assertion_source?: string;
  root_cause?:               string;
  financial_exposure?:       string;
  linked_decision?:          string;
}

export interface BulkImportError {
  row:    number;
  reason: string;
}

export interface BulkImportResult {
  imported:    number;
  skipped:     number;
  duplicates?: number;
  errors:      BulkImportError[];
}

export interface AIInsightRequest {
  target:     'all' | 'empty' | 'selected';
  notes?:     string;
  risk_ids?:  string[];
  overwrite?: boolean;
}

export interface AIInsightResult {
  updated:     number;
  skipped:     number;
  failed:      number;
  updated_ids: string[];
  failed_ids:  string[];
}

export interface RecycleBinItem {
  bin_id:     string;
  item_type:  string;
  item_id:    string;
  summary:    string;
  deleted_by: string;
  deleted_at: string;
  days_left:  number;
}

export interface ConcentrationItem { name: string; count: number; }
export interface TopOwner          { name: string; score: number; }

export interface RiskStats {
  exposure_index:  { pct: number; label: string; total: number; };
  risk_volume:     { total: number; high_critical: number; };
  concentration:   ConcentrationItem[];
  top_owner:       TopOwner | null;
  control_signal:  { eff_pct: number; avg_residual: number; residual_max: number; signal_msg: string; signal_class: string; };
}
// ── Register views, score preview and side-panel context (UI step 5) ──────────
// Every figure and sentence here is computed by the backend (services/risk.py).

export const RISK_TITLE_MAX = 80;

export interface RiskViewCounts {
  all:            number;
  exceeds:        number;
  elevated:       number;
  undecided:      number;
  past_target:    number;
  elevated_label: string;
  avg_residual:   number | null;
  residual_max:   number;
}

export interface ScorePreviewRequest {
  likelihood:             number;
  impact_score:           number;
  control_effectiveness?: number | null;
  category?:              string | null;
}

export interface ScoreBreakdown {
  severity:        number;
  level:           string;
  level_index:     number;
  is_elevated:     boolean;
  residual:        number;
  residual_max:    number;
  ce_level:        number | null;
  ce_scale:        number;
  ce_label:        string;
  ce_pct:          number;
  threshold:       number | null;
  appetite_status: 'within' | 'near' | 'exceeds' | null;
  note:            string;
}

export interface RiskHistoryItem {
  at:      string | null;
  user:    string | null;
  action:  string | null;
  summary: string | null;
}

export interface RiskLinkedIncident {
  id:          string;
  title:       string | null;
  severity:    string | null;
  status:      string | null;
  reported_at: string | null;
}

export interface RiskContext {
  score:     ScoreBreakdown;
  history:   RiskHistoryItem[];
  incidents: RiskLinkedIncident[];
  owner_answers: OwnerPendingAnswer[];
}

/** Short-lived link to view a risk's evidence document (GET /risks/{id}/evidence/link). */
export interface EvidenceLink {
  url:        string;
  name:       string;
  mime:       string;
  expires_in: number;
}

/** What the risk form asks to change about the evidence document when it saves. */
export interface EvidenceChange {
  file:   File | null;   // a new document to upload (replaces any current one)
  remove: boolean;       // remove the current document; ignored when file is set
}
