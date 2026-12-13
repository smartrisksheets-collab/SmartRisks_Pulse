// src/pages/PulseNotice.tsx
// The one-time Pulse use notice at /notice, outside the main layout (like /expired).
// RequireNotice sends a signed-in user here while GET /me says notice_required,
// remembering where they were going. Nothing else opens until they tick the box
// and continue (POST /me/notice), or sign out.
// /notice?view=1 shows the version the user accepted, read-only, from My profile.

import { useEffect, useState, type KeyboardEvent } from 'react';
import { Navigate, useLocation, useNavigate, useSearchParams, type Location } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '../store/authStore';
import { useAuth } from '../hooks/useAuth';
import { PROFILE_KEY, acceptNotice, useProfile } from '../services/profile';
import { NOTICE_ICON_PATHS, NOTICE_TEXT, type NoticePart, type NoticeVersion } from '../utils/noticeText';

// axios says "Network Error" when no answer came back; show the app's own wording.
const errorText = (err: unknown, fallback: string): string =>
  err instanceof Error && err.message && err.message !== 'Network Error' ? err.message : fallback;

function targetOf(state: unknown): string {
  const from = (state as { from?: Location } | null)?.from;
  if (!from || from.pathname === '/notice') return '/';
  return `${from.pathname}${from.search ?? ''}${from.hash ?? ''}`;
}

function NoticeLogo() {
  return (
    <svg className="pl-notice-logo" viewBox="0 0 34 34" role="img" aria-label="SmartRisk logo">
      <rect width="34" height="34" rx="4" fill="#ffffff" />
      <path d="M17 8.5 26 25H8z" fill="#01b88e" />
    </svg>
  );
}

function NoticeParts({ parts }: { parts: NoticePart[] }) {
  return (
    <>
      {parts.map((p, i) => {
        if (typeof p === 'string') return <span key={i}>{p}</span>;
        if ('strong' in p) return <strong key={i}>{p.strong}</strong>;
        return <a key={i} href={p.href} target="_blank" rel="noopener noreferrer">{p.link}</a>;
      })}
    </>
  );
}

function NoticeBody({ notice }: { notice: NoticeVersion }) {
  return (
    <div className="pl-notice-blocks">
      {notice.blocks.map(b => (
        <div className="pl-notice-block" key={b.title}>
          <span className="pl-notice-icon" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              {NOTICE_ICON_PATHS[b.icon].map(d => <path key={d} d={d} />)}
            </svg>
          </span>
          <div>
            <p className="pl-notice-block-title">{b.title}</p>
            <p className="pl-notice-block-text"><NoticeParts parts={b.body} /></p>
          </div>
        </div>
      ))}
    </div>
  );
}

function NoticeShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="pl-notice-page">
      <div className="pl-notice-wrap">
        <header className="pl-notice-brand">
          <NoticeLogo />
          <div>
            <p className="pl-notice-product">SmartRisk Pulse</p>
            <p className="pl-notice-tagline">Risk register and risk intelligence</p>
          </div>
        </header>
        {children}
      </div>
    </main>
  );
}

export default function PulseNotice() {
  const token = useAuthStore(s => s.token);
  const location = useLocation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const viewOnly = params.get('view') === '1';
  const queryClient = useQueryClient();
  const { logout } = useAuth();
  const { data: profile, isError, refetch, isFetching } = useProfile();
  const [checkedFor, setCheckedFor] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Always ask the server on arrival: another tab may have accepted already.
  useEffect(() => {
    if (token) void queryClient.invalidateQueries({ queryKey: PROFILE_KEY });
  }, [token, queryClient]);

  if (!token) return <Navigate to="/login" replace />;

  if (isError && !profile) {
    return (
      <NoticeShell>
        <p className="pl-notice-error" role="alert">We could not check your account. Check your connection and try again.</p>
        <div className="pl-notice-actions">
          <button type="button" className="pl-notice-cta" disabled={isFetching} onClick={() => void refetch()}>
            {isFetching ? 'Trying again…' : 'Try again'}
          </button>
          <p className="pl-notice-foot"><button type="button" className="pl-notice-link" onClick={() => void logout()}>Sign out</button></p>
        </div>
      </NoticeShell>
    );
  }
  if (!profile) return <div className="pl-notice-page" aria-busy="true" />;

  const version = viewOnly ? profile.notice_version : profile.current_notice_version;
  if (viewOnly && !version) return <Navigate to="/profile" replace />;
  if (!viewOnly && !profile.notice_required) return <Navigate to={targetOf(location.state)} replace />;

  const notice = version ? NOTICE_TEXT[version] : undefined;
  if (!notice) {
    return (
      <NoticeShell>
        <p className="pl-notice-error" role="alert">
          Notice version {version ?? ''} could not be shown. Refresh the page, or sign out and try again later.
        </p>
        <p className="pl-notice-foot"><button type="button" className="pl-notice-link" onClick={() => void logout()}>Sign out</button></p>
      </NoticeShell>
    );
  }

  const first = profile.first_name.trim() || 'there';
  const checked = checkedFor === version;
  const toggle = () => { if (!saving) setCheckedFor(checked ? null : version); };
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); toggle(); }
  };

  async function onContinue() {
    if (!checked || !version) return;
    setSaving(true);
    setError('');
    try {
      const next = await acceptNotice(version);
      queryClient.setQueryData(PROFILE_KEY, next);
      navigate(targetOf(location.state), { replace: true });
    } catch (err: unknown) {
      // Keep the box ticked. A changed notice (409) reloads the new text through /me.
      setError(errorText(err, 'Network error. Please check your connection and try again.'));
      void queryClient.invalidateQueries({ queryKey: PROFILE_KEY });
    } finally {
      setSaving(false);
    }
  }

  return (
    <NoticeShell>
      <section aria-labelledby="pn-title">
        <p className="pl-notice-eyebrow">Important notice · version {version}</p>
        <h1 id="pn-title" className="pl-notice-title">{viewOnly ? 'Pulse use notice' : `Before you start, ${first}`}</h1>
        <p className="pl-notice-lead">
          {viewOnly ? 'This is the notice you accepted.' : 'Please read this once. It takes about a minute.'}
        </p>
        <NoticeBody notice={notice} />
      </section>

      {viewOnly ? (
        <div className="pl-notice-actions">
          <button type="button" className="pl-notice-cta pl-on" onClick={() => navigate('/profile')}>Back to My profile</button>
        </div>
      ) : (
        <>
          <div className={`pl-notice-check${checked ? ' pl-on' : ''}`} role="checkbox" aria-checked={checked}
            aria-labelledby="pn-agree" tabIndex={0} onClick={toggle} onKeyDown={onKey}>
            <span className="pl-notice-box" aria-hidden="true">
              {checked && (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 5 5 9-10" /></svg>
              )}
            </span>
            <span id="pn-agree" className="pl-notice-agree">{notice.agreement}</span>
          </div>

          <div className="pl-notice-actions">
            {error && <p className="pl-notice-error" role="alert">{error}</p>}
            <button type="button" className={`pl-notice-cta${checked ? ' pl-on' : ''}`} disabled={!checked || saving} onClick={() => void onContinue()}>
              {saving ? 'Saving…' : checked ? 'Continue to SmartRisk Pulse' : 'Tick the box above to continue'}
            </button>
            <p className="pl-notice-foot">
              We save the date, time and notice version on your profile. You'll only see this again if the notice changes.{' '}
              <button type="button" className="pl-notice-link" onClick={() => void logout()}>Sign out</button>
            </p>
          </div>
        </>
      )}
    </NoticeShell>
  );
}
