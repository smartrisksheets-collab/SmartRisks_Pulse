// src/utils/routeChunks.ts
// Pages that are downloaded on demand. App.tsx renders the *Page components, and
// prefetchLikelyPages() calls the same loaders, so a prefetch fills exactly the
// file the route will ask for.

import { createElement, lazy, useState, type ComponentType } from 'react';
import { useAuthStore } from '../store/authStore';

interface PageModule { default: ComponentType }

// A lazy page whose code, once downloaded (by a click or a prefetch), draws at once.
// React.lazy alone suspends for one frame even when the file is already here, and
// with router transitions off that frame would flash the page spinner.
function definePage(importer: () => Promise<PageModule>): [ComponentType, () => Promise<PageModule>] {
  let loaded: ComponentType | null = null;
  const load = () => importer().then(m => { loaded = m.default; return m; });
  const Lazy = lazy(load);
  function Page() {
    // Chosen once per mount, so a page never swaps component type (and loses state) mid-life.
    const [Ready] = useState(() => loaded);
    return createElement(Ready ?? Lazy);
  }
  return [Page, load];
}

export const [RiskRegisterPage, loadRiskRegister] = definePage(() => import('../pages/RiskRegister'));
export const [IncidentsPage, loadIncidents] = definePage(() => import('../pages/Incidents'));
export const [RiskFormPagePage, loadRiskFormPage] = definePage(() => import('../pages/RiskFormPage'));
export const [IncidentFormPagePage, loadIncidentFormPage] = definePage(() => import('../pages/IncidentFormPage'));
export const [CreateWorkspacePage, loadCreateWorkspace] = definePage(() => import('../pages/CreateWorkspace'));
export const [AnalyticsPage, loadAnalytics] = definePage(() => import('../pages/Analytics'));
export const [ReportBuilderPage, loadReportBuilder] = definePage(() => import('../pages/ReportBuilder'));
export const [SettingsPage, loadSettings] = definePage(() => import('../pages/Settings'));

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
