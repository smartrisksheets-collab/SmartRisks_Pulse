// src/components/ui/EmptyGuide.tsx
// The guide a page shows while the workspace has no data for it: what the page
// is for, why it matters, and one or two first actions the user is allowed to take.

import { Link } from 'react-router-dom';
import type { LucideIcon } from 'lucide-react';
import Explain from '../help/Explain';
import type { EmptyGuideText } from '../../utils/emptyGuides';

export interface EmptyGuideAction {
  label: string;
  to?: string;
  onClick?: () => void;
}

interface EmptyGuideProps {
  guide: EmptyGuideText;
  icon: LucideIcon;
  /** Only the actions this user may take. Empty shows the read-only line. */
  actions: EmptyGuideAction[];
  /** Draw as its own card (pages where it sits above other content). */
  card?: boolean;
}

export default function EmptyGuide({ guide, icon: Icon, actions, card = false }: EmptyGuideProps) {
  const canAct = actions.length > 0;
  return (
    <section className={card ? 'pl-eg pl-eg-card' : 'pl-eg'} aria-label={guide.title}>
      <div className="pl-eg-icon" aria-hidden="true"><Icon size={24} /></div>
      <h2 className="pl-eg-title">{guide.title}</h2>
      <p className="pl-eg-text">{guide.what}</p>
      <p className="pl-eg-text">{guide.why}</p>
      {canAct && guide.steps && (
        <ol className="pl-eg-steps">
          {guide.steps.map(s => <li key={s}>{s}</li>)}
        </ol>
      )}
      {canAct ? (
        <div className="pl-eg-actions">
          {actions.map((a, i) => {
            const cls = `pl-btn ${i === 0 ? 'pl-btn-primary' : 'pl-btn-secondary'}`;
            return a.to
              ? <Link key={a.label} className={cls} to={a.to}>{a.label}</Link>
              : <button key={a.label} type="button" className={cls} onClick={a.onClick}>{a.label}</button>;
          })}
        </div>
      ) : (
        <p className="pl-eg-text pl-eg-readonly">{guide.readOnly}</p>
      )}
      <p className="pl-eg-help">
        <Explain id={guide.helpId} label={guide.helpLabel} />
      </p>
    </section>
  );
}
