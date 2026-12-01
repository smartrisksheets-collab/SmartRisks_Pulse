// src/pages/OwnerFollowUp.tsx
// Answers that owners sent back through their emailed link. Answers that need a
// check (proposed action, already done, resolved, not mine) change nothing until
// someone here approves them. The Awaiting owner tab lists items no owner answered
// or that could not be emailed. The backend lists only the record types the user
// may manage, and re-checks that permission on every action.

import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  listOwnerResponses, approveOwnerResponse, rejectOwnerResponse, listOwnerAwaiting, closeOwnerRequest,
} from '../services/ownerLoop';
import { useLookups } from '../hooks/useLookups';
import { useToast } from '../hooks/useToast';
import { usePaged } from '../hooks/usePaged';
import { Pager } from '../components/ui/Pager';
import { formatDate } from '../utils/format';
import { OWNER_AWAITING_PILL, OWNER_FOLLOWUP_TABS, OWNER_REVIEW_PILL } from '../types/ownerLoop';
import type { OwnerAwaitingItem, OwnerFollowUpTab, OwnerResponseItem } from '../types/ownerLoop';

const KEY = ['owner-loop', 'responses'] as const;
const AWAITING_KEY = ['owner-loop', 'awaiting'] as const;

function ReviewPill({ item }: { item: OwnerResponseItem }) {
  const p = OWNER_REVIEW_PILL[item.review_status ?? 'none'];
  return <span className={`status-pill ${p.cls}`}>{p.label}</span>;
}

function ReviewModal({ item, onClose }: { item: OwnerResponseItem; onClose: () => void }) {
  const qc = useQueryClient();
  const toast = useToast();
  const { lookups } = useLookups();
  const [note, setNote] = useState('');
  const [newOwner, setNewOwner] = useState('');
  const pending = item.review_status === 'pending';
  const reassign = pending && item.answer === 'not_mine';
  const owners = (lookups?.risk_owner ?? []).filter(o => o !== item.owner_name);

  const decide = useMutation({
    mutationFn: (approve: boolean) => {
      const payload = { note: note.trim() || undefined, new_owner: reassign && approve ? newOwner : undefined };
      return approve ? approveOwnerResponse(item.id, payload) : rejectOwnerResponse(item.id, payload);
    },
    onSuccess: (_r, approve) => {
      qc.invalidateQueries({ queryKey: KEY });
      toast(approve ? 'Approved. The record is updated.' : 'Rejected. The record is unchanged.', 'success');
      onClose();
    },
    onError: (e: Error) => toast(e.message || 'Could not save the review.', 'error'),
  });

  return (
    <div className="modal-backdrop show">
      <div className="modal modal-tall" style={{ maxWidth: 600 }} role="dialog" aria-modal="true" aria-labelledby="ofu-title">
        <div className="modal-hd">
          <div>
            <h2 className="modal-title" id="ofu-title">{item.record_id}</h2>
            <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2 }}>{item.title}</div>
          </div>
          <button className="btn-icon" onClick={onClose} aria-label="Close">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>
        <div className="modal-bd">
          <div className="sub-pills">
            <ReviewPill item={item} />
            <span className={`status-pill ${item.record_type === 'incident' ? 'triage-rerouted' : 'triage-pending'}`}>
              {item.record_type === 'incident' ? 'Incident' : 'Risk'}
            </span>
          </div>
          <div className="sub-meta">
            <span className="sub-meta-email">{item.responder_name}</span>
            {item.responder_email && <><span>·</span><span>{item.responder_email}</span></>}
            <span>·</span>
            <span>{formatDate(item.responded_at)}</span>
          </div>
          <div className="sub-field">
            <span className="sub-label">Asked because</span>
            <div className="sub-value">{item.trigger_label} (owner on the record: {item.owner_name})</div>
          </div>
          <div className="sub-field">
            <span className="sub-label">Answer</span>
            <div className="sub-value">{item.answer_label}</div>
          </div>
          {Object.entries(item.details).map(([label, value]) => (
            <div className="sub-field" key={label}>
              <span className="sub-label">{label}</span>
              <div className="sub-value" style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{value}</div>
            </div>
          ))}
          {!pending && item.review_status && (
            <div className="sub-field">
              <span className="sub-label">Review</span>
              <div className="sub-value">
                {OWNER_REVIEW_PILL[item.review_status].label} by {item.reviewed_by ?? 'unknown'} on {formatDate(item.reviewed_at)}
                {item.review_note ? `. ${item.review_note}` : ''}
              </div>
            </div>
          )}
          {pending && (
            <div className="sub-action-panel">
              <div className="sub-action-title">Your review</div>
              {reassign && (
                <div className="field" style={{ marginBottom: 12 }}>
                  <label htmlFor="ofu-owner">New owner <span style={{ color: '#ef4444' }}>*</span></label>
                  <select id="ofu-owner" value={newOwner} onChange={e => setNewOwner(e.target.value)}>
                    <option value="">Choose from the Dept/Risk Owner list…</option>
                    {owners.map(o => <option key={o} value={o}>{o}</option>)}
                  </select>
                  <span className="field-hint">Approving moves the {item.record_type} to this owner and emails them.</span>
                </div>
              )}
              <div className="field">
                <label htmlFor="ofu-note">Note <span style={{ fontWeight: 400 }}>(optional, kept in the audit log)</span></label>
                <textarea id="ofu-note" maxLength={1000} value={note} onChange={e => setNote(e.target.value)} />
              </div>
              <div className="sub-actions-bar">
                <button className="btn btn-primary btn-compact"
                  disabled={decide.isPending || (reassign && !newOwner)}
                  onClick={() => decide.mutate(true)}>
                  {decide.isPending && decide.variables === true ? 'Approving…' : 'Approve'}
                </button>
                <button className="btn btn-secondary btn-compact" disabled={decide.isPending} onClick={() => decide.mutate(false)}>
                  {decide.isPending && decide.variables === false ? 'Rejecting…' : 'Reject'}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

const LOADING = (
  <div style={{ padding: 32, textAlign: 'center' }}><div className="sr-spinner" style={{ margin: '0 auto' }} /></div>
);

function AnswersPanel({ pendingOnly }: { pendingOnly: boolean }) {
  const [openId, setOpenId] = useState<string | null>(null);
  const { data, isLoading, isError } = useQuery({
    queryKey: [...KEY, pendingOnly],
    queryFn: () => listOwnerResponses(pendingOnly),
    staleTime: 30_000,
  });
  const rows = data ?? [];
  const paged = usePaged(rows);
  const open = rows.find(r => r.id === openId) ?? null;

  return (
    <>
      <p className="sf-help" style={{ margin: '0 0 12px' }}>
        Answers from owners who used their emailed link. Simple answers are already saved on the record.
        Proposed actions, “already done”, “resolved” and “not mine” wait here for your approval.
      </p>
      {isLoading ? LOADING : isError ? (
        <div className="empty-state"><div className="empty-desc">Could not load owner answers. Please reload the page.</div></div>
      ) : !rows.length ? (
        <div className="empty-state">
          <div className="empty-title">{pendingOnly ? 'Nothing waiting for review' : 'No owner answers yet'}</div>
          <div className="empty-desc">Answers appear here when an owner responds to a follow-up email.</div>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Record</th>
                <th>Owner</th>
                <th>Answer</th>
                <th>Answered by</th>
                <th>Date</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {paged.rows.map(item => (
                <tr key={item.id} style={{ cursor: 'pointer' }} tabIndex={0}
                  onClick={() => setOpenId(item.id)}
                  onKeyDown={e => { if (e.key === 'Enter') setOpenId(item.id); }}>
                  <td style={{ fontSize: 13, maxWidth: 280 }}>
                    <div style={{ fontWeight: 700, fontFamily: 'monospace' }}>{item.record_id}</div>
                    <div style={{ color: 'var(--muted)', fontSize: 12, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {item.title}
                    </div>
                  </td>
                  <td style={{ fontSize: 13 }}>{item.owner_name}</td>
                  <td style={{ fontSize: 13 }}>{item.answer_label}</td>
                  <td style={{ fontSize: 13 }}>{item.responder_name}</td>
                  <td style={{ fontSize: 12, color: 'var(--muted)', whiteSpace: 'nowrap' }}>{formatDate(item.responded_at)}</td>
                  <td><ReviewPill item={item} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pager p={paged} />
      {open && <ReviewModal key={open.id} item={open} onClose={() => setOpenId(null)} />}
    </>
  );
}

function CloseModal({ item, onClose }: { item: OwnerAwaitingItem; onClose: () => void }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [note, setNote] = useState('');
  const close = useMutation({
    mutationFn: () => closeOwnerRequest(item.id, note.trim()),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: AWAITING_KEY });
      qc.invalidateQueries({ queryKey: ['dashboard', 'home'] });
      toast('Closed. It is off the Awaiting owner list.', 'success');
      onClose();
    },
    onError: (e: Error) => toast(e.message || 'Could not close it.', 'error'),
  });

  return (
    <div className="modal-backdrop show">
      <div className="modal" style={{ maxWidth: 520 }} role="dialog" aria-modal="true" aria-labelledby="ofu-close-title">
        <div className="modal-hd">
          <div>
            <h2 className="modal-title" id="ofu-close-title">{item.record_id}</h2>
            <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2 }}>{item.title}</div>
          </div>
          <button className="btn-icon" onClick={onClose} aria-label="Close">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>
        <div className="modal-bd">
          <div className="sub-pills">
            <span className={`status-pill ${OWNER_AWAITING_PILL[item.status]}`}>{item.status_label}</span>
          </div>
          <div className="sub-field">
            <span className="sub-label">Asked because</span>
            <div className="sub-value">{item.trigger_label}{item.owner_name ? ` (owner: ${item.owner_name})` : ''}</div>
          </div>
          <div className="sub-field">
            <span className="sub-label">History</span>
            <div className="sub-value">
              Raised {formatDate(item.raised_at)}
              {item.sent_at && `, emailed ${formatDate(item.sent_at)}`}
              {item.reminded_at && `, reminded ${formatDate(item.reminded_at)}`}
              {item.awaiting_at && `, no answer by ${formatDate(item.awaiting_at)}`}
            </div>
          </div>
          <div className="field">
            <label htmlFor="ofu-close-note">How was it followed up? <span style={{ color: '#ef4444' }}>*</span></label>
            <textarea id="ofu-close-note" maxLength={1000} value={note} onChange={e => setNote(e.target.value)}
              placeholder="For example: called the owner, they will update the risk this week." />
            <span className="field-hint">Kept in the audit log. Any link sent for this item stops working.</span>
          </div>
          <div className="sub-actions-bar">
            <button className="btn btn-primary btn-compact" disabled={close.isPending || !note.trim()} onClick={() => close.mutate()}>
              {close.isPending ? 'Closing…' : 'Close item'}
            </button>
            <button className="btn btn-secondary btn-compact" disabled={close.isPending} onClick={onClose}>Cancel</button>
          </div>
        </div>
      </div>
    </div>
  );
}

function AwaitingPanel() {
  const [openId, setOpenId] = useState<string | null>(null);
  const { data, isLoading, isError } = useQuery({
    queryKey: AWAITING_KEY,
    queryFn: listOwnerAwaiting,
    staleTime: 30_000,
  });
  const rows = data ?? [];
  const paged = usePaged(rows);
  const open = rows.find(r => r.id === openId) ?? null;

  return (
    <>
      <p className="sf-help" style={{ margin: '0 0 12px' }}>
        Items an owner has not answered after the reminder, and items with no owner, no owner email, or an email that bounced.
        Follow them up yourself, then close them here with a note.
      </p>
      {isLoading ? LOADING : isError ? (
        <div className="empty-state"><div className="empty-desc">Could not load the list. Please reload the page.</div></div>
      ) : !rows.length ? (
        <div className="empty-state">
          <div className="empty-title">Nothing is waiting on an owner</div>
          <div className="empty-desc">Items appear here when an owner does not answer, or cannot be emailed.</div>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Record</th>
                <th>Owner</th>
                <th>Asked because</th>
                <th>Since</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {paged.rows.map(item => (
                <tr key={item.id} style={{ cursor: 'pointer' }} tabIndex={0}
                  onClick={() => setOpenId(item.id)}
                  onKeyDown={e => { if (e.key === 'Enter') setOpenId(item.id); }}>
                  <td style={{ fontSize: 13, maxWidth: 280 }}>
                    <div style={{ fontWeight: 700, fontFamily: 'monospace' }}>{item.record_id}</div>
                    <div style={{ color: 'var(--muted)', fontSize: 12, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {item.title}
                    </div>
                  </td>
                  <td style={{ fontSize: 13 }}>{item.owner_name || 'None'}</td>
                  <td style={{ fontSize: 13 }}>{item.trigger_label}</td>
                  <td style={{ fontSize: 12, color: 'var(--muted)', whiteSpace: 'nowrap' }}>
                    {formatDate(item.awaiting_at ?? item.raised_at)}
                  </td>
                  <td><span className={`status-pill ${OWNER_AWAITING_PILL[item.status]}`}>{item.status_label}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pager p={paged} />
      {open && <CloseModal key={open.id} item={open} onClose={() => setOpenId(null)} />}
    </>
  );
}

function isTab(v: string | null): v is OwnerFollowUpTab {
  return OWNER_FOLLOWUP_TABS.some(t => t.id === v);
}

export default function OwnerFollowUp() {
  const [params, setParams] = useSearchParams();
  const raw = params.get('tab');
  const tab: OwnerFollowUpTab = isTab(raw) ? raw : 'review';

  return (
    <div>
      <div className="card">
        <div className="card-title" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontWeight: 800 }}>Owner Follow-up</span>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }} role="tablist">
            {OWNER_FOLLOWUP_TABS.map(t => (
              <button key={t.id} role="tab" aria-selected={tab === t.id}
                className={`btn btn-compact ${tab === t.id ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setParams(t.id === 'review' ? {} : { tab: t.id }, { replace: true })}>
                {t.label}
              </button>
            ))}
          </div>
        </div>
        {tab === 'awaiting' ? <AwaitingPanel /> : <AnswersPanel key={tab} pendingOnly={tab === 'review'} />}
      </div>
    </div>
  );
}
