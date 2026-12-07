// src/components/ownerLoop/PendingOwnerAnswers.tsx
// On a risk or incident side panel: owner answers that wait for the risk team,
// such as "Not mine" with the suggested owner. The record does not change until
// someone approves the answer on Owner Follow-up.

import { Link } from 'react-router-dom';
import { formatDate } from '../../utils/format';
import type { OwnerPendingAnswer } from '../../types/ownerLoop';

interface Props {
  answers:   OwnerPendingAnswer[];
  record:    'risk' | 'incident';
  canReview: boolean;
}

export default function PendingOwnerAnswers({ answers, record, canReview }: Props) {
  if (answers.length === 0) return null;
  return (
    <section className="pl-sect">
      <h3 className="pl-label">Owner answer waiting for review</h3>
      {answers.map(a => (
        <div key={a.id} className="pl-note pl-owner-ans">
          <p className="pl-p">
            <strong>{a.answer_label}</strong> from {a.responder_name || a.owner_name}
            {a.responded_at && <>, {formatDate(a.responded_at)}</>}. This {record} does not change until the answer is approved.
          </p>
          {Object.keys(a.details).length > 0 && (
            <dl className="pl-dl pl-dl-one">
              {Object.entries(a.details).map(([label, value]) => (
                <div key={label}><dt>{label}</dt><dd className="pl-rr-pre">{value}</dd></div>
              ))}
            </dl>
          )}
          {canReview && (
            <Link className="pl-link-strong" to={`/owner-follow-up?open=${encodeURIComponent(a.id)}`}>Review this answer</Link>
          )}
        </div>
      ))}
    </section>
  );
}
