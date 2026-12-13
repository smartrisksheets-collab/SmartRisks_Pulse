// src/utils/splash.ts
// The app-start loading screen lives in index.html so it shows before the
// bundle loads. Call hideSplash() once the first screen can be drawn. It is
// safe to call more than once and does nothing when the splash is gone.
export function hideSplash(): void {
  (window as Window & { hideSplash?: () => void }).hideSplash?.();
}
