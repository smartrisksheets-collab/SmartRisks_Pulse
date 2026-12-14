// src/utils/splash.ts
// The loading screen lives in index.html so it can show before the bundle loads.
// It shows once per page load: after sign-in and the Pulse notice, until the
// first page is ready (Home's data, or any other page as soon as it opens).
// index.html shows it at start only for a signed-in account that already
// accepted the notice (NOTICE_OK_KEY holds that account's id).

import { prefetchLikelyPages } from './routeChunks';

type SplashWindow = Window & { showSplash?: () => void; hideSplash?: (minMs?: number) => void };

/** The first screen keeps the loading screen up at least this long (partner's choice): one full
    cycle of its three messages, 1.5 s each, in index.html. Slower loads still wait for the data. */
export const SPLASH_MIN_MS = 4500;

export const NOTICE_OK_KEY = 'sr-notice-ok';

// Pages outside the notice gate: the loading screen never stays up on them.
// Same list as the start check in index.html.
const UNGATED_PREFIXES = [
  '/login', '/register', '/forgot-password', '/reset-password', '/external/',
  '/submit/', '/respond/', '/accept-invite', '/expired', '/verify-pin', '/notice',
];

export function isUngatedPath(path: string): boolean {
  return path === '/workspaces' || UNGATED_PREFIXES.some(p => path.startsWith(p));
}

let firstScreenDone = false;

/** Closes the loading screen. Without minMs it closes almost at once (sign-in, notice, errors). */
export function hideSplash(minMs?: number): void {
  (window as SplashWindow).hideSplash?.(minMs);
}

/** Called when the first gated page is about to draw. Shows the loading screen once per page load. */
export function startFirstScreen(): void {
  if (!firstScreenDone) (window as SplashWindow).showSplash?.();
}

/** Called when that first page has what it needs. Later pages never show the loading screen. */
export function firstScreenReady(): void {
  if (firstScreenDone) return;
  firstScreenDone = true;
  hideSplash(SPLASH_MIN_MS);
  prefetchLikelyPages();
}

/** Remembers whether this account accepted the notice, so a reload can show the loading screen at once. */
export function rememberNotice(accountId: string, accepted: boolean): void {
  try {
    if (accepted) localStorage.setItem(NOTICE_OK_KEY, accountId);
    else if (localStorage.getItem(NOTICE_OK_KEY) === accountId) localStorage.removeItem(NOTICE_OK_KEY);
  } catch { /* storage blocked: the screen just shows later */ }
}

/** Page loading messages, the same wording as the loading screen in index.html. */
export const SLOW_NETWORK_MS = 8000;
export const LOADING_PAGE_TEXT = 'Loading page';
export const SLOW_NETWORK_TEXT = 'Network may be slow. Please wait a little longer.';
export const OFFLINE_TEXT = 'No network. Please check your internet connection.';
