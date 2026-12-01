// src/services/ownerLoop.ts

import { apiGet, apiPatch } from './api';
import type { OwnerLoopSettings, OwnerLoopSettingsPatch } from '../types/ownerLoop';

export async function getOwnerLoopSettings(): Promise<OwnerLoopSettings> {
  return apiGet<OwnerLoopSettings>('/api/v1/owner-loop/settings');
}

export async function patchOwnerLoopSettings(payload: OwnerLoopSettingsPatch): Promise<OwnerLoopSettings> {
  return apiPatch<OwnerLoopSettings>('/api/v1/owner-loop/settings', payload);
}
