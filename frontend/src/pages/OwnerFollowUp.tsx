// src/pages/OwnerFollowUp.tsx
// Answers that owners sent back through their emailed link. Answers that need a
// check (proposed action, already done, resolved, not mine) change nothing until
// someone here approves them. The backend lists only the record types the user
// may manage, and re-checks that permission on approve and reject.

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { listOwnerResponses, approveOwnerResponse, rejectOwnerResponse } from '../services/ownerLoop';
import { useLookups } from '../hooks/useLookups';
import { useToast } from '../hooks/useToast';
import { usePaged } from '../hooks/usePaged';
import { Pager } from '../components/ui/Pager';
import { formatDate } from '../utils/format';
import { OWNER_REVIEW_PILL } from '../types/ownerLoop';
import type { OwnerResponseItem } from '../types/ownerLoop';

const KEY = ['owner-loop', 'responses'] as const;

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

export default function OwnerFollowUp() {
  const [pendingOnly, setPendingOnly] = useState(true);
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
    <div>
      <div className="card">
        <div className="card-title" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontWeight: 800 }}>Owner Follow-up</span>
          <div style={{ display: 'flex', gap: 8 }}>
            <button className={`btn btn-compact ${pendingOnly ? 'btn-primary' : 'btn-secondary'}`}
              aria-pressed={pendingOnly} onClick={() => { setPendingOnly(true); paged.setPage(1); }}>
              Needs review
            </button>
            <button className={`btn btn-compact ${!pendingOnly ? 'btn-primary' : 'btn-secondary'}`}
              aria-pressed={!pendingOnly} onClick={() => { setPendingOnly(false); paged.setPage(1); }}>
              All answers
            </button>
          </div>
        </div>
        <p className="sf-help" style={{ margin: '0 0 12px' }}>
          Answers from owners who used their emailed link. Simple answers are already saved on the record.
          Proposed actions, “already done”, “resolved” and “not mine” wait here for your approval.
        </p>

        {isLoading ? (
          <div style={{ padding: 32, textAlign: 'center' }}><div className="sr-spinner" style={{ margin: '0 auto' }} /></div>
        ) : isError ? (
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
      </div>
      {open && <ReviewModal key={open.id} item={open} onClose={() => setOpenId(null)} />}
    </div>
  );
}
