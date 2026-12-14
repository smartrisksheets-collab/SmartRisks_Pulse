import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { GoogleOAuthProvider } from '@react-oauth/google';
import { useAuthStore } from './store/authStore';
import type { Permissions } from './types/auth';
import type { ModuleKey } from './types/api';
import { ToastProvider } from './components/layout/Toast';
import { applyCachedBrandColors } from './utils/brand';
import { hideSplash, isUngatedPath } from './utils/splash';
import {
  loadAnalytics, loadCreateWorkspace, loadIncidentFormPage, loadIncidents,
  loadReportBuilder, loadRiskFormPage, loadRiskRegister, loadSettings,
} from './utils/routeChunks';
import { useProfile } from './services/profile';
import RequireNotice from './components/layout/RequireNotice';

// ── Eager: shell, sign-in flow and Home (the first screens) ──────────────
import NotFound       from './pages/NotFound';
import PageShell      from './components/layout/PageShell';
import Login          from './pages/Login';
import Register       from './pages/Register';
import ForgotPassword from './pages/ForgotPassword';
import ResetPassword  from './pages/ResetPassword';
import WorkspacePicker from './pages/WorkspacePicker';
import VerifyPin      from './pages/VerifyPin';
import SetupReady     from './pages/SetupReady';
import AcceptInvite   from './pages/AcceptInvite';
import PlanExpired    from './pages/PlanExpired';
import PulseNotice    from './pages/PulseNotice';
import Home           from './pages/Home';

// Apply the last workspace colors before React draws anything, so pages do not flash teal.
applyCachedBrandColors();

// ── Lazy: heavy or infrequently visited pages ─────────────────────────────
const RiskRegister     = lazy(loadRiskRegister);
const Incidents        = lazy(loadIncidents);
const RiskFormPage     = lazy(loadRiskFormPage);
const IncidentFormPage = lazy(loadIncidentFormPage);
const CreateWorkspace  = lazy(loadCreateWorkspace);
const ReportBuilder    = lazy(loadReportBuilder);
const Analytics        = lazy(loadAnalytics);
const Settings         = lazy(loadSettings);
const Frameworks       = lazy(() => import('./pages/Frameworks'));
const Help             = lazy(() => import('./pages/Help'));
const MyProfile        = lazy(() => import('./pages/MyProfile'));
const AuditLog         = lazy(() => import('./pages/AuditLog'));
const Users            = lazy(() => import('./pages/Users'));
const ExternalRisk     = lazy(() => import('./pages/ExternalRisk'));
const ExternalIncident = lazy(() => import('./pages/ExternalIncident'));
const ExternalSubmit   = lazy(() => import('./pages/ExternalSubmit'));
const TriageQueue      = lazy(() => import('./pages/TriageQueue'));
const TokenManager     = lazy(() => import('./pages/TokenManager'));
const OwnerRespond     = lazy(() => import('./pages/OwnerRespond'));
const OwnerFollowUp    = lazy(() => import('./pages/OwnerFollowUp'));

function PageLoader() {
  return (
    <div className="page-loader">
      <div className="sr-spinner" />
    </div>
  );
}

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30_000 } },
});

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { token, claims } = useAuthStore();
  const location = useLocation();
  if (!token) return <Navigate to="/login" state={{ from: location }} replace />;
  if (claims?.pending_tenant_id && !claims?.active_tenant_id) return <Navigate to="/verify-pin" replace />;
  if (!claims?.active_tenant_id) return <Navigate to="/workspaces" replace />;
  return <RequireNotice>{children}</RequireNotice>;
}

// Workspace setup: an account with no workspace yet accepts the notice first.
// An account that already has workspaces is asked once it enters one.
function RequireNoticeBeforeSetup({ children }: { children: React.ReactNode }) {
  const claims = useAuthStore(s => s.claims);
  if ((claims?.workspaces ?? []).length > 0) return <>{children}</>;
  return <RequireNotice>{children}</RequireNotice>;
}

// The loading screen never stays up when signed out, on pages outside the notice
// gate, or while the notice (or a failed /me) is shown. Gated pages close it
// through RequireNotice and Home (utils/splash).
function SplashHider() {
  const token = useAuthStore(s => s.token);
  const { pathname } = useLocation();
  const { data, isError } = useProfile();
  const close = !token || isUngatedPath(pathname) || (isError && !data) || !!data?.notice_required;
  useEffect(() => { if (close) hideSplash(); }, [close, pathname]);
  return null;
}

// One permission, or a list where any one is enough.
function RequirePermission({ permission, children }: { permission: keyof Permissions | (keyof Permissions)[]; children: React.ReactNode }) {
  const claims = useAuthStore(s => s.claims);
  const needed = Array.isArray(permission) ? permission : [permission];
  if (!needed.some(p => claims?.permissions?.[p])) return <Navigate to="/" replace />;
  return <>{children}</>;
}

function RequireModule({ module: mod, children }: { module: ModuleKey; children: React.ReactNode }) {
  const claims = useAuthStore(s => s.claims);
  if (!(claims?.modules ?? []).includes(mod)) return <Navigate to="/" replace />;
  return <>{children}</>;
}

function RequireToken({ children }: { children: React.ReactNode }) {
  const { token, claims } = useAuthStore();
  if (!token) return <Navigate to="/login" replace />;
  if (claims?.pending_tenant_id && !claims?.active_tenant_id) return <Navigate to="/verify-pin" replace />;
  return <>{children}</>;
}

// function Placeholder({ title }: { title: string }) {
//   return (
//     <div className="card">
//       <div className="card-title">{title}</div>
//       <p className="muted small" style={{ marginTop: 8 }}>Coming in a future phase.</p>
//     </div>
//   );
// }

const _gid = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;

export default function App() {
  const appContent = (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
      <BrowserRouter>
        <SplashHider />
        <Routes>
          <Route path="/login"           element={<Login />} />
          <Route path="/register"        element={<Register />} />
          <Route path="/forgot-password"      element={<ForgotPassword />} />
          <Route path="/reset-password"       element={<ResetPassword />} />
          <Route path="/external/risk"     element={<Suspense fallback={<PageLoader />}><ExternalRisk /></Suspense>} />
          <Route path="/external/incident" element={<Suspense fallback={<PageLoader />}><ExternalIncident /></Suspense>} />
          <Route path="/submit/:token"     element={<Suspense fallback={<PageLoader />}><ExternalSubmit /></Suspense>} />
          <Route path="/respond/:token"    element={<Suspense fallback={<PageLoader />}><OwnerRespond /></Suspense>} />
          <Route path="/accept-invite"        element={<AcceptInvite />} />

          <Route path="/expired"    element={<PlanExpired />} />
          <Route path="/notice"     element={<PulseNotice />} />
          <Route path="/verify-pin" element={<VerifyPin />} />
          <Route path="/workspaces" element={
            <RequireToken><WorkspacePicker /></RequireToken>
          } />

          <Route path="/workspaces/create" element={
            <RequireToken><RequireNoticeBeforeSetup><Suspense fallback={<PageLoader />}><CreateWorkspace /></Suspense></RequireNoticeBeforeSetup></RequireToken>
          } />

          <Route path="/workspaces/ready" element={
            <RequireAuth><SetupReady /></RequireAuth>
          } />

          <Route path="/*" element={
            <RequireAuth>
              <PageShell>
                <Suspense fallback={<PageLoader />}>
                  <Routes>
                    <Route path="/"          element={<Home />} />
                    <Route path="/analytics" element={<Analytics />} />
                    <Route path="/risks"     element={<RequireModule module="risk"><RiskRegister /></RequireModule>} />
                    <Route path="/incidents" element={<RequireModule module="incident"><Incidents /></RequireModule>} />
                    <Route path="/incidents/new"           element={<RequireModule module="incident"><RequirePermission permission="manage_incidents"><IncidentFormPage /></RequirePermission></RequireModule>} />
                    <Route path="/incidents/:id/edit"      element={<RequireModule module="incident"><RequirePermission permission="manage_incidents"><IncidentFormPage /></RequirePermission></RequireModule>} />
                    <Route path="/reports"   element={<ReportBuilder />} />
                    <Route path="/audit"     element={<RequirePermission permission="manage_settings"><AuditLog /></RequirePermission>} />
                    <Route path="/users"     element={<RequirePermission permission="manage_users"><Users /></RequirePermission>} />
                    <Route path="/settings"   element={<RequirePermission permission="manage_settings"><Settings /></RequirePermission>} />
                    <Route path="/risks/new"               element={<RequireModule module="risk"><RequirePermission permission="manage_risks"><RiskFormPage /></RequirePermission></RequireModule>} />
                    <Route path="/risks/:id/edit"          element={<RequireModule module="risk"><RequirePermission permission="manage_risks"><RiskFormPage /></RequirePermission></RequireModule>} />
                    <Route path="/risks/triage"            element={<RequireModule module="risk"><RequirePermission permission="manage_risks"><TriageQueue /></RequirePermission></RequireModule>} />
                    <Route path="/risks/submission-links"  element={<RequireModule module="risk"><RequirePermission permission="manage_risks"><TokenManager /></RequirePermission></RequireModule>} />
                    <Route path="/owner-follow-up" element={<RequirePermission permission={['manage_risks', 'manage_incidents']}><OwnerFollowUp /></RequirePermission>} />
                    <Route path="/frameworks" element={<Frameworks />} />
                    <Route path="/help"       element={<Help />} />
                    <Route path="/profile"    element={<MyProfile />} />
                    <Route path="*"           element={<NotFound />} />
                  </Routes>
                </Suspense>
              </PageShell>
            </RequireAuth>
          } />
        </Routes>
      </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );

  return _gid
    ? <GoogleOAuthProvider clientId={_gid}>{appContent}</GoogleOAuthProvider>
    : appContent;
}