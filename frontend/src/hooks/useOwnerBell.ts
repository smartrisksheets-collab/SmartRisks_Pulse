// src/hooks/useOwnerBell.ts
// New owner answers for the top bar bell and the Owner Follow-up sidebar count.
// One query, shared by both. It runs only for users who may review owner answers,
// and checks again every minute while the tab is open.

import { useQuery } from '@tanstack/react-query';
import { useAuthStore } from '../store/authStore';
import { getOwnerBell } from '../services/ownerLoop';
import { OWNER_BELL_KEY, OWNER_BELL_POLL_MS } from '../types/ownerLoop';

export function useOwnerBell() {
  const claims = useAuthStore((s) => s.claims);
  const enabled = !!(claims?.permissions?.manage_risks || claims?.permissions?.manage_incidents);
  const query = useQuery({
    queryKey: [...OWNER_BELL_KEY, claims?.active_tenant_id ?? ''],
    queryFn: getOwnerBell,
    enabled,
    staleTime: 30_000,
    refetchInterval: OWNER_BELL_POLL_MS,
  });
  return { enabled, data: enabled ? query.data : undefined };
}
