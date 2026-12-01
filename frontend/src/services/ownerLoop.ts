// src/services/ownerLoop.ts

import { apiGet, apiPatch, apiPost } from './api';
import type {
  OwnerAwaitingItem, OwnerLoopSettings, OwnerLoopSettingsPatch, OwnerResponseItem, OwnerReviewDecision,
} from '../types/ownerLoop';

export async function getOwnerLoopSettings(): Promise<OwnerLoopSettings> {
  return apiGet<OwnerLoopSettings>('/api/v1/owner-loop/settings');
}

export async function patchOwnerLoopSettings(payload: OwnerLoopSettingsPatch): Promise<OwnerLoopSettings> {
  return apiPatch<OwnerLoopSettings>('/api/v1/owner-loop/settings', payload);
}

export async function listOwnerResponses(pending: boolean): Promise<OwnerResponseItem[]> {
  return apiGet<OwnerResponseItem[]>(`/api/v1/owner-loop/responses?pending=${pending}`);
}

export async function approveOwnerResponse(id: string, payload: OwnerReviewDecision): Promise<{ review_status: string }> {
  return apiPost<{ review_status: string }>(`/api/v1/owner-loop/responses/${encodeURIComponent(id)}/approve`, payload);
}

export async function rejectOwnerResponse(id: string, payload: OwnerReviewDecision): Promise<{ review_status: string }> {
  return apiPost<{ review_status: string }>(`/api/v1/owner-loop/responses/${encodeURIComponent(id)}/reject`, payload);
}

export async function listOwnerAwaiting(): Promise<OwnerAwaitingItem[]> {
  return apiGet<OwnerAwaitingItem[]>('/api/v1/owner-loop/awaiting');
}

export async function closeOwnerRequest(id: string, note: string): Promise<{ status: string }> {
  return apiPost<{ status: string }>(`/api/v1/owner-loop/requests/${encodeURIComponent(id)}/close`, { note });
}
