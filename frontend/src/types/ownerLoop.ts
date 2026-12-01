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
