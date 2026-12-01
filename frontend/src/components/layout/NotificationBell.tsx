// src/components/layout/NotificationBell.tsx
// Top bar bell for owner answers. The red count is answers that arrived since this
// user last opened the bell. Opening it marks them seen. Each row opens the answer
// on Owner Follow-up. Shown only to users who may review owner answers.

import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Bell } from 'lucide-react';
import { useOwnerBell } from '../../hooks/useOwnerBell';
import { markOwnerBellSeen } from '../../services/ownerLoop';
import { timeAgo } from '../../utils/feedEvents';
import { OWNER_BELL_KEY } from '../../types/ownerLoop';
import type { OwnerBellItem } from '../../types/ownerLoop';

function answerPath(item: OwnerBellItem): string {
  const id = encodeURIComponent(item.id);
  return item.needs_review ? `/owner-follow-up?open=${id}` : `/owner-follow-up?tab=all&open=${id}`;
}

export default function NotificationBell() {
  const { enabled, data } = useOwnerBell();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  // Rows that were new when the bell opened stay highlighted until it closes.
  const [fresh, setFresh] = useState<Set<string>>(new Set());
  const ref = useRef<HTMLDivElement>(null);

  const seen = useMutation({
    mutationFn: markOwnerBellSeen,
    onSuccess: () => qc.invalidateQueries({ queryKey: OWNER_BELL_KEY }),
  });

  useEffect(() => {
    if (!open) return;
    function onOut(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') setOpen(false);
    }
    document.addEventListener('mousedown', onOut);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onOut);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  if (!enabled) return null;
  const unread = data?.unread ?? 0;
  const review = data?.needs_review ?? 0;
  const items = data?.items ?? [];

  function toggle() {
    if (open) { setOpen(false); return; }
    setFresh(new Set(items.filter(i => i.unread).map(i => i.id)));
    setOpen(true);
    if (unread > 0) seen.mutate();
  }

  function go(path: string) {
    setOpen(false);
    navigate(path);
  }

  const label = unread > 0
    ? `Owner answers, ${unread} new`
    : 'Owner answers';

  return (
    <div className="topbar-dd-wrap" ref={ref}>
      <button
        type="button"
        className="topbar-theme-btn bell-btn"
        onClick={toggle}
        aria-expanded={open}
        aria-haspopup="true"
        aria-label={label}
        title={label}
      >
        <Bell size={16} />
        {unread > 0 && <span className="bell-count" aria-hidden="true">{unread > 99 ? '99+' : unread}</span>}
      </button>
      {open && (
        <div className="topbar-dropdown bell-panel" role="region" aria-label="Owner answers">
          <div className="bell-head">
            <span className="bell-title">Owner answers</span>
            {review > 0 && (
              <button type="button" className="bell-link" onClick={() => go('/owner-follow-up')}>
                {review} need{review === 1 ? 's' : ''} review
              </button>
            )}
          </div>
          {items.length === 0 ? (
            <p className="bell-empty">No owner answers yet. They appear here when an owner replies to a follow-up email.</p>
          ) : (
            <ul className="bell-list">
              {items.map(item => (
                <li key={item.id}>
                  <button
                    type="button"
                    className={`bell-item${fresh.has(item.id) ? ' bell-item-new' : ''}`}
                    onClick={() => go(answerPath(item))}
                  >
                    <span className="bell-item-top">
                      <span className="bell-rid">{item.record_id}</span>
                      {item.needs_review && <span className="bell-tag">Needs review</span>}
                      <span className="bell-when">{timeAgo(item.responded_at)}</span>
                    </span>
                    <span className="bell-item-title">{item.title}</span>
                    <span className="bell-item-answer">{item.owner_name}: {item.answer_label}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div className="topbar-dropdown-divider" />
          <button type="button" className="topbar-dropdown-item" onClick={() => go('/owner-follow-up?tab=all')}>
            See all owner answers
          </button>
        </div>
      )}
    </div>
  );
}
