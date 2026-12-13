// src/components/layout/RequireNotice.tsx
// Gate for the Pulse use notice. Waits for GET /me (the loading screen stays up),
// then sends the user to /notice while notice_required is true, remembering the
// page they wanted. If /me fails, the user gets a retry and Sign out, never the app.

import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useProfile } from '../../services/profile';

export default function RequireNotice({ children }: { children: ReactNode }) {
  const location = useLocation();
  const { data, isError } = useProfile();
  if (isError && !data) return <Navigate to="/notice" state={{ from: location }} replace />;
  if (!data) return <div className="page-loader"><div className="sr-spinner" /></div>;
  if (data.notice_required) return <Navigate to="/notice" state={{ from: location }} replace />;
  return <>{children}</>;
}
