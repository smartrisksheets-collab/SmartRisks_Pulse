// src/utils/routeChunks.ts
// Page loaders for pages that are downloaded on demand. App.tsx builds its lazy
// routes from these, and prefetchLikelyPages() calls the same loaders, so a
// prefetch fills exactly the file the route will ask for.

import { useAuthStore } from '../store/authStore';

export const loadRiskRegister = () => import('../pages/RiskRegister');
export const loadIncidents = () => import('../pages/Incidents');
export const loadRiskFormPage = () => import('../pages/RiskFormPage');
export const loadIncidentFormPage = () => import('../pages/IncidentFormPage');
export const loadCreateWorkspace = () => import('../pages/CreateWorkspace');
export const loadAnalytics = () => import('../pages/Analytics');
export const loadReportBuilder = () => import('../pages/ReportBuilder');
export const loadSettings = () => import('../pages/Settings');

interface NetworkInformationLike { saveData?: boolean; effectiveType?: string }

// Data Saver on, or a 2G connection: never download pages the user did not ask for.
function networkAllowsPrefetch(): boolean {
  const conn = (navigator as Navigator & { connection?: NetworkInformationLike }).connection;
  if (!conn) return true;
  if (conn.saveData) return false;
  return !['slow-2g', '2g'].includes(conn.effectiveType ?? '');
}

let prefetched = false;

/** After the first page is ready: quietly download the code of the pages this user is most likely to open next. */
export function prefetchLikelyPages(): void {
  if (prefetched || !networkAllowsPrefetch()) return;
  prefetched = true;
  const claims = useAuthStore.getState().claims;
  const modules = claims?.modules ?? [];
  const loaders: (() => Promise<unknown>)[] = [];
  if (modules.includes('risk')) loaders.push(loadRiskRegister);
  if (modules.includes('incident')) loaders.push(loadIncidents);
  loaders.push(loadAnalytics, loadReportBuilder);
  if (claims?.permissions?.manage_settings) loaders.push(loadSettings);

  // One at a time, when the browser is idle, so the user's own clicks come first.
  const idle = (cb: () => void) => {
    const w = window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number };
    if (w.requestIdleCallback) w.requestIdleCallback(cb, { timeout: 3000 });
    else window.setTimeout(cb, 1500);
  };
  const next = () => {
    const load = loaders.shift();
    if (!load) return;
    load().catch(() => { /* a failed prefetch just loads on click */ }).finally(() => idle(next));
  };
  idle(next);
}
