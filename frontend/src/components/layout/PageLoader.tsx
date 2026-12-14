// src/components/layout/PageLoader.tsx
// Shown while a page's code or first data loads: a visible spinner, a label, and
// the same slow and offline messages as the app loading screen.

import { useEffect, useState } from 'react';
import { LOADING_PAGE_TEXT, OFFLINE_TEXT, SLOW_NETWORK_MS, SLOW_NETWORK_TEXT } from '../../utils/splash';

export default function PageLoader() {
  const [slow, setSlow] = useState(false);
  const [offline, setOffline] = useState(() => !navigator.onLine);

  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), SLOW_NETWORK_MS);
    const update = () => setOffline(!navigator.onLine);
    window.addEventListener('online', update);
    window.addEventListener('offline', update);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('online', update);
      window.removeEventListener('offline', update);
    };
  }, []);

  const note = offline ? OFFLINE_TEXT : slow ? SLOW_NETWORK_TEXT : '';
  return (
    <div className="page-loader" role="status" aria-live="polite">
      <div className="page-loader-ring" aria-hidden="true" />
      <div className="page-loader-label">{LOADING_PAGE_TEXT}</div>
      <div className={offline ? 'page-loader-note page-loader-offline' : 'page-loader-note'}>{note}</div>
    </div>
  );
}
