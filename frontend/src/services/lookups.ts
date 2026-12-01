// src/services/lookups.ts

import { apiGet, apiPatch } from './api';

export interface Lookups {
  category:          string[];
  treatment:         string[];
  likelihood:        string[];
  impact_level:      string[];
  risk_owner:        string[];
  incident_category: string[];
  incident_severity: string[];
  business_unit:     string[];
  incident_category_map: Record<string, string[]>;
  risk_owner_emails: Record<string, string>;
  updated_at:        string | null;
}

export type LookupPatch = Partial<Omit<Lookups, 'updated_at'>>;

export type LookupListKey = Exclude<keyof LookupPatch, 'incident_category_map' | 'risk_owner_emails'>;

export async function getLookups(): Promise<Lookups> {
  return apiGet<Lookups>('/api/v1/lookups');
}

export async function patchLookups(payload: LookupPatch): Promise<Lookups> {
  return apiPatch<Lookups>('/api/v1/lookups', payload);
}

export interface LookupUsage {
  field: string;
  value: string;
  count: number;
  risks: number;
  incidents: number;
}

export async function checkUsage(field: string, value: string): Promise<LookupUsage> {
  return apiGet<LookupUsage>(
    `/api/v1/lookups/usage?field=${encodeURIComponent(field)}&value=${encodeURIComponent(value)}`
  );
}