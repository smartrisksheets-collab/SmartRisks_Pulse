// src/utils/noticeText.ts
// The Pulse use notice, kept here by version so "View notice" on My profile
// shows the exact text the user accepted. The current version comes from the
// backend (settings.CURRENT_NOTICE_VERSION via GET /me). Add the new text here
// in the same change that bumps it, and keep every older version.
// Bump the version only for a real change: every account must accept again.

export const TERMS_URL = 'https://smartrisksheets.com/terms/';
export const PRIVACY_URL = 'https://smartrisksheets.com/privacy/';

export type NoticeIcon = 'chart' | 'person' | 'sparkle' | 'mail' | 'shield';

// Plain text, bold text, or a link that opens in a new tab.
export type NoticePart = string | { strong: string } | { link: string; href: string };

export interface NoticeBlock {
  icon: NoticeIcon;
  title: string;
  body: NoticePart[];
}

export interface NoticeVersion {
  blocks: NoticeBlock[];
  agreement: string;
}

// SVG path data for the block icons (24x24, stroked).
export const NOTICE_ICON_PATHS: Record<NoticeIcon, string[]> = {
  chart: ['M3 3v18h18', 'm7 14 4-4 3 3 5-6'],
  person: ['M20 21a8 8 0 0 0-16 0', 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8z'],
  sparkle: ['M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z', 'M19 17l.8 2.2L22 20l-2.2.8L19 23l-.8-2.2L16 20l2.2-.8z'],
  mail: ['M5 5h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z', 'm3 7 9 6 9-6'],
  shield: ['M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z'],
};

export const NOTICE_TEXT: Record<string, NoticeVersion> = {
  '1.0': {
    blocks: [
      {
        icon: 'chart',
        title: 'Decision support, not assurance',
        body: [
          'Risk scores, the Health and Pressure cards, appetite flags, briefs and reports help you manage risk. They are ',
          { strong: 'for decision support only' },
          '. They are not an audit opinion, an assurance report or a regulatory filing.',
        ],
      },
      {
        icon: 'person',
        title: 'Your data, your judgement',
        body: ['Your team enters the data in Pulse and is responsible for checking it. Final risk decisions stay with your organisation.'],
      },
      {
        icon: 'sparkle',
        title: 'How AI is used',
        body: [
          "Risk insights, incident analysis, dashboard summaries and report narratives send the risk or incident details they need to Anthropic's Claude to draft text. AI can make mistakes, so review every AI draft before you rely on it or share it. Admins set the prompt policy in AI Settings.",
        ],
      },
      {
        icon: 'mail',
        title: 'Emails to owners',
        body: ['Follow-ups go to the owners your team names, who may be outside your organisation. Those emails carry only the reference, title, rating and due date.'],
      },
      {
        icon: 'shield',
        title: 'Liability',
        body: [
          'SmartRisk Sheets Technologies Limited accepts no liability for loss arising from reliance on any Pulse output alone. The full terms are in our ',
          { link: 'Terms of Service', href: TERMS_URL },
          ' and ',
          { link: 'Privacy Policy', href: PRIVACY_URL },
          '.',
        ],
      },
    ],
    agreement:
      "I have read and understood this notice, including how AI is used. I agree that Pulse outputs support my organisation's risk decisions and do not replace them.",
  },
};

/** "10 Dec 2026, 2:48 PM (GMT+1)" in the browser's time zone. Empty input gives "Not recorded". */
export function formatAcceptedAt(iso: string | null | undefined): string {
  if (!iso) return 'Not recorded';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return 'Not recorded';
  const parts = new Intl.DateTimeFormat('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
    hour: 'numeric', minute: '2-digit', hour12: true, timeZoneName: 'short',
  }).formatToParts(d);
  const get = (t: Intl.DateTimeFormatPartTypes) => parts.find(p => p.type === t)?.value ?? '';
  return `${get('day')} ${get('month')} ${get('year')}, ${get('hour')}:${get('minute')} ${get('dayPeriod').toUpperCase()} (${get('timeZoneName')})`;
}
