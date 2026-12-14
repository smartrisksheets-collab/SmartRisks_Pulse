// src/components/layout/RequireNotice.tsx
// Gate for the Pulse use notice. Waits for GET /me (small spinner), then sends
// the user to /notice while notice_required is true, remembering the page they
// wanted. If /me fails, the user gets a retry and Sign out, never the app.
// Once through, the loading screen shows until the first page is ready
// (Home calls firstScreenReady when its data arrives; other pages are ready on open).

import { useEffect, useLayoutEffect, type ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useProfile } from '../../services/profile';
import { useAuthStore } from '../../store/authStore';
import { firstScreenReady, rememberNotice, startFirstScreen } from '../../utils/splash';

function FirstScreen({ waitsForHome, children }: { waitsForHome: boolean; children: ReactNode }) {
  // Before paint, so the page never flashes ahead of the loading screen.
  useLayoutEffect(() => { startFirstScreen(); }, []);
  useEffect(() => { if (!waitsForHome) firstScreenReady(); }, [waitsForHome]);
  return <>{children}</>;
}

export default function RequireNotice({ children }: { children: ReactNode }) {
  const location = useLocation();
  const accountId = useAuthStore(s => s.claims?.sub ?? '');
  const { data, isError } = useProfile();
  const required = data?.notice_required;

  useEffect(() => {
    if (accountId && required !== undefined) rememberNotice(accountId, !required);
  }, [accountId, required]);

  if (isError && !data) return <Navigate to="/notice" state={{ from: location }} replace />;
  if (!data) return <div className="page-loader"><div className="sr-spinner" /></div>;
  if (data.notice_required) return <Navigate to="/notice" state={{ from: location }} replace />;
  return <FirstScreen waitsForHome={location.pathname === '/'}>{children}</FirstScreen>;
}
