// Response of GET /api/v1/home. Every figure and sentence is built by the backend.
import type { ActivityEntry, IncidentFeedEntry, RecommendedAction, UnifiedBrief } from './dashboard';

export interface HomeTile {
  value: number | null;
  status: string | null;
  note: string;
}

export interface HomeTiles {
  health: HomeTile;
  outside_appetite: HomeTile;
  open_incidents: HomeTile;
  open_high: number;
  open_actions: HomeTile;
}

export type HomeTargetKind = 'risk' | 'risks' | 'incident' | 'incidents' | 'category' | 'none';

export interface HomeAction extends RecommendedAction {
  target_kind: HomeTargetKind;
}

export interface HomeRiskRow {
  id: string;
  title: string | null;
  level: string | null;
  residual: number | null;
  tags: string[];
}

export interface HomeIncidentRow {
  id: string;
  title: string | null;
  severity: string | null;
  status: string | null;
  tags: string[];
}

export type SetupStepKey =
  | 'workspace' | 'matrix' | 'appetite' | 'risks' | 'incidents' | 'team' | 'briefings' | 'followup';

export interface HomeSetupStep {
  key: SetupStepKey;
  done: boolean;
}

// Setup status, worked out on the backend (services/home.py build_setup).
export interface HomeSetup {
  matrix: boolean;
  appetite: boolean;
  risks: boolean;
  incidents: boolean;
  team: boolean;
  briefings: boolean;
  followup: boolean;
  steps: HomeSetupStep[];
  done_count: number;
  total: number;
  percent: number;
  first_run: boolean;
}

export type DayPart = 'morning' | 'afternoon' | 'evening';

export interface HomeData {
  first_name: string | null;
  workspace: string;
  // Workspace clock from the Settings time zone, worked out on the backend.
  timezone: string;
  local_date: string | null;
  day_part: DayPart;
  status: string;
  confidence: string;
  verdict: string;
  focus: { kind: 'risk' | 'incident'; id: string } | null;
  tiles: HomeTiles;
  actions: HomeAction[];
  actions_total: number;
  top_risks: HomeRiskRow[];
  open_incidents: HomeIncidentRow[];
  activity_feed: ActivityEntry[];
  incident_feed: IncidentFeedEntry[];
  brief: UnifiedBrief | null;
  setup: HomeSetup;
  // Owner follow-ups the risk team has to pick up (no answer after reminder, no owner, no email).
  // review_*: owner answers waiting for someone here to approve or reject.
  owner_awaiting: { risks: number; incidents: number; review_risks: number; review_incidents: number };
}
