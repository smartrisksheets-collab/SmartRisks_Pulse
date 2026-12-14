// src/pages/OwnerRespond.tsx
// Public page behind the link in an owner follow-up email. No sign-in: the link
// token is the only credential, it works once and expires. The page shows only
// the summary the email already carried and the answers the backend offers.

import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import type { RespondAnswer, RespondField, RespondResult, RespondView } from '../types/ownerLoop';

const API = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
const UNAVAILABLE = 'This link is not valid. Please ask the risk team for a new one.';

type Phase =
  | { kind: 'loading' }
  | { kind: 'gone'; message: string }
  | { kind: 'form'; view: RespondView }
  | { kind: 'done'; view: RespondView; result: RespondResult };

function ShieldIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none"
      stroke="#01b88e" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
    </svg>
  );
}

function Brandbar({ workspace, logoUrl }: { workspace: string; logoUrl: string | null }) {
  // The workspace logo from Settings; the shield shows when there is none or it fails to load.
  const [failed, setFailed] = useState(false);
  return (
    <div className="sf-brandbar">
      {logoUrl && !failed
        ? <img className="sf-logo" src={logoUrl} alt={`${workspace || 'Workspace'} logo`} onError={() => setFailed(true)} />
        : <div className="sf-mark"><ShieldIcon /></div>}
      <div>
        <strong className="sf-brand-name">{workspace || 'SmartRisk Pulse'}</strong>
        <span className="sf-brand-sub">Follow-up</span>
      </div>
    </div>
  );
}

function FieldInput({ field, value, today, onChange }: {
  field: RespondField; value: string; today: string; onChange: (v: string) => void;
}) {
  const id = `or-${field.key}`;
  if (field.type === 'textarea') {
    return <textarea id={id} className="sf-input" rows={3} maxLength={2000} value={value} onChange={e => onChange(e.target.value)} />;
  }
  if (field.type === 'select') {
    return (
      <select id={id} className="sf-input" value={value} onChange={e => onChange(e.target.value)}>
        <option value="">Choose…</option>
        {(field.options ?? []).map(o => <option key={o} value={o}>{o}</option>)}
      </select>
    );
  }
  const type = field.type === 'date' ? 'date' : field.type === 'url' ? 'url' : 'text';
  return (
    <input id={id} className="sf-input" type={type} value={value}
      min={field.type === 'date' ? today : undefined}
      inputMode={field.type === 'money' ? 'decimal' : undefined}
      maxLength={field.type === 'url' ? 500 : field.type === 'date' ? undefined : 200}
      placeholder={field.type === 'url' ? 'https://' : field.type === 'money' ? '0.00' : undefined}
      onChange={e => onChange(e.target.value)} />
  );
}

async function readEnvelope(res: Response): Promise<{ data: unknown; error: string | null }> {
  try {
    const body = await res.json() as { data?: unknown; error?: unknown };
    return { data: body.data ?? null, error: typeof body.error === 'string' ? body.error : null };
  } catch {
    return { data: null, error: null };
  }
}

export default function OwnerRespond() {
  const { token } = useParams<{ token: string }>();
  const [phase, setPhase] = useState<Phase>({ kind: 'loading' });
  const [answer, setAnswer] = useState<RespondAnswer | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [website, setWebsite] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errMsg, setErrMsg] = useState('');

  useEffect(() => {
    let live = true;
    fetch(`${API}/api/v1/respond/${encodeURIComponent(token ?? '')}`)
      .then(async res => {
        const env = await readEnvelope(res);
        if (!live) return;
        if (res.ok && env.data) {
          const view = env.data as RespondView;
          setPhase({ kind: 'form', view });
          setName(view.owner_name);
        } else if (res.status === 429) {
          setPhase({ kind: 'gone', message: 'Too many attempts from this device. Please wait a minute and reload the page.' });
        } else {
          setPhase({ kind: 'gone', message: env.error ?? UNAVAILABLE });
        }
      })
      .catch(() => { if (live) setPhase({ kind: 'gone', message: 'Network error. Please check your connection and reload the page.' }); });
    return () => { live = false; };
  }, [token]);

  function pick(a: RespondAnswer) {
    setAnswer(a);
    setValues({});
    setErrMsg('');
  }

  async function handleSubmit(view: RespondView) {
    setErrMsg('');
    if (!answer) { setErrMsg('Choose an answer first.'); return; }
    const missing = answer.fields.find(f => f.required && !(values[f.key] ?? '').trim());
    if (missing) { setErrMsg(`${missing.label} is required.`); return; }
    if (!name.trim()) { setErrMsg('Your name is required.'); return; }

    const fields: Record<string, string> = {};
    answer.fields.forEach(f => {
      const v = (values[f.key] ?? '').trim();
      if (v) fields[f.key] = v;
    });

    setSubmitting(true);
    try {
      const res = await fetch(`${API}/api/v1/respond/${encodeURIComponent(token ?? '')}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          answer: answer.key,
          responder_name: name.trim(),
          responder_email: email.trim() || null,
          fields,
          website,
        }),
      });
      const env = await readEnvelope(res);
      if (res.ok && env.data) {
        setPhase({ kind: 'done', view, result: env.data as RespondResult });
      } else if (res.status === 410) {
        setPhase({ kind: 'gone', message: env.error ?? UNAVAILABLE });
      } else if (res.status === 429) {
        setErrMsg('Too many attempts from this device. Please wait a minute and try again.');
      } else {
        setErrMsg(env.error ?? 'Your answer could not be saved. Please check it and try again.');
      }
    } catch {
      setErrMsg('Network error. Please check your connection and try again.');
    } finally {
      setSubmitting(false);
    }
  }

  if (phase.kind === 'loading') return (
    <div className="sf-page">
      <div className="sf-wrap">
        <div className="sf-head" style={{ borderRadius: 14 }}>
          <div style={{ textAlign: 'center', padding: '24px 0' }}>
            <div className="page-loader-ring" style={{ margin: '0 auto' }} role="status" aria-label="Loading" />
          </div>
        </div>
      </div>
    </div>
  );

  if (phase.kind === 'gone') return (
    <div className="sf-page">
      <div className="sf-wrap">
        <Brandbar workspace="" logoUrl={null} />
        <div className="sf-head" style={{ borderRadius: 14 }}>
          <div className="sf-invalid">
            <h2>This link is not available</h2>
            <p>{phase.message}</p>
          </div>
        </div>
      </div>
    </div>
  );

  const view = phase.view;
  const noun = view.record_type === 'risk' ? 'risk' : 'incident';

  if (phase.kind === 'done') return (
    <div className="sf-page">
      <div className="sf-wrap">
        <Brandbar workspace={view.workspace} logoUrl={view.logo_url} />
        <div className="sf-head" style={{ borderRadius: 14 }}>
          <div className="sf-success">
            <svg width="52" height="52" viewBox="0 0 24 24" fill="none" stroke="#01b88e"
              strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ margin: '0 auto' }}>
              <circle cx="12" cy="12" r="10"/>
              <polyline points="9 12 11 14 15 10"/>
            </svg>
            <h2>Answer received</h2>
            <span className="sf-ref">{view.ref}</span>
            <p style={{ marginTop: 10 }}>{phase.result.message} You can close this page.</p>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="sf-page">
      <div className="sf-wrap">
        <Brandbar workspace={view.workspace} logoUrl={view.logo_url} />

        <div className="sf-head">
          <h1>Your {noun} needs a response</h1>
          <p>Hello {view.owner_name}. The risk team asked you to look at this {noun}. Choose the answer that fits and send it. It takes about a minute.</p>
          <div className="sf-ctx">
            <span>{view.ref}</span>
            <span>·</span>
            <span>{view.rating}</span>
            {view.due && <><span>·</span><span>Due: {view.due}</span></>}
          </div>
        </div>

        <div className="sf-form">
          <div className="sf-sect">
            <div className="sf-sect-head">
              <div className="sf-sect-num">1</div>
              <h3>What this is about</h3>
            </div>
            <div className="sf-field">
              <label className="sf-label">{noun === 'risk' ? 'Risk' : 'Incident'}</label>
              <div className="sf-dept-static">{view.title}</div>
            </div>
            <div className="sf-callout sf-callout-grey">
              <div><strong>Why you are getting this:</strong> {view.reason}</div>
            </div>
          </div>

          <div className="sf-sect">
            <div className="sf-sect-head">
              <div className="sf-sect-num">2</div>
              <h3>Your answer</h3>
            </div>
            <div className="sf-choices">
              {view.answers.map(a => (
                <button key={a.key} type="button"
                  className={`sf-choice${answer?.key === a.key ? ' on' : ''}`}
                  aria-pressed={answer?.key === a.key}
                  onClick={() => pick(a)}>
                  <p className="sf-choice-title">{a.label}</p>
                  <span className="sf-choice-sub">{a.help}</span>
                </button>
              ))}
            </div>
            {answer && answer.fields.length > 0 && (
              <div style={{ marginTop: 16 }}>
                {answer.fields.map(f => (
                  <div className="sf-field" key={f.key}>
                    <label className="sf-label" htmlFor={`or-${f.key}`}>
                      {f.label} {f.required ? <span className="sf-req">*</span> : <span className="sf-opt">optional</span>}
                    </label>
                    {f.help && <p className="sf-help">{f.help}</p>}
                    <FieldInput field={f} value={values[f.key] ?? ''} today={view.today}
                      onChange={v => setValues(prev => ({ ...prev, [f.key]: v }))} />
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="sf-sect">
            <div className="sf-sect-head">
              <div className="sf-sect-num">3</div>
              <h3>About you</h3>
            </div>
            <div className="sf-grid2">
              <div className="sf-field">
                <label className="sf-label" htmlFor="or-name">Your name <span className="sf-req">*</span></label>
                <input id="or-name" className="sf-input" type="text" maxLength={120}
                  value={name} onChange={e => setName(e.target.value)} />
              </div>
              <div className="sf-field">
                <label className="sf-label" htmlFor="or-email">Your email <span className="sf-opt">optional</span></label>
                <input id="or-email" className="sf-input" type="email" maxLength={320} placeholder="name@company.com"
                  value={email} onChange={e => setEmail(e.target.value)} />
              </div>
            </div>
          </div>

          {/* Honeypot: hidden from people, bots fill it and get a silent success. */}
          <input type="text" name="website" autoComplete="off" tabIndex={-1} aria-hidden="true"
            style={{ display: 'none' }} value={website} onChange={e => setWebsite(e.target.value)} />

          <div className="sf-foot">
            {errMsg && <p className="sf-err" role="alert">{errMsg}</p>}
            <button className="sf-submit" onClick={() => handleSubmit(view)} disabled={submitting || !answer}>
              {submitting ? 'Sending…' : 'Send my answer'}
            </button>
            <p className="sf-privacy">
              Your answer and name are saved on the {noun} and shown to the risk team.
              This link works once and expires on {view.expires_at}.
            </p>
          </div>
        </div>

        <p className="sf-pagefoot">Powered by SmartRisk Pulse</p>
      </div>
    </div>
  );
}
