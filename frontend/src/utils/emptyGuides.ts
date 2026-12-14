// src/utils/emptyGuides.ts
// Wording for the guides shown on a page while the workspace has no data for it.
// One place to edit: each guide says what the page is for, why it matters and
// what to do first. Buttons are chosen by the page, by permission.

export interface EmptyGuideText {
  title: string;
  what: string;
  why: string;
  /** Short first steps, shown only to users who can take them. */
  steps?: string[];
  /** Shown instead of steps and buttons to users who cannot act. */
  readOnly: string;
  helpId: string;
  helpLabel: string;
}

export const EMPTY_GUIDES = {
  risks: {
    title: 'Start your risk register',
    what: 'The register is the list of risks your organisation faces, each scored for likelihood and impact.',
    why: 'Home, Analytics and your reports all build from it, so this is the first place to start.',
    steps: [
      'Add a risk by hand, or import the spreadsheet you already keep',
      'Set an owner and a decision for each one',
      'Pulse scores it and flags anything outside your appetite',
    ],
    readOnly: 'Risks appear here once someone with access adds them.',
    helpId: 'add-risk',
    helpLabel: 'How adding a risk works',
  },
  incidents: {
    title: 'Record incidents as they happen',
    what: 'An incident is something that went wrong, or nearly did: a loss, an outage, a fraud attempt, a complaint.',
    why: 'Linking incidents to risks shows which risks are actually happening, and feeds your Analytics.',
    readOnly: 'Incidents appear here once someone with access logs them.',
    helpId: 'incident-workflow',
    helpLabel: 'How incidents move from new to closed',
  },
  analytics: {
    title: 'Your analytics fill in as you add data',
    what: 'Every figure here comes from your risks and incidents. This workspace has none yet.',
    why: 'Add a few risks first. Trends start after the first nightly snapshot.',
    readOnly: 'Figures appear here once risks or incidents are added.',
    helpId: 'analytics',
    helpLabel: 'How Analytics is calculated',
  },
  reports: {
    title: 'Reports use your live data',
    what: 'Each section shows the current figures from your register and incidents.',
    why: 'With no risks yet, most sections would be empty. Add risks first, then come back to build the report.',
    readOnly: 'Sections fill in once risks are added to the register.',
    helpId: 'report-builder',
    helpLabel: 'How the Report Builder works',
  },
  users: {
    title: 'Bring your team in',
    what: 'You are the only member of this workspace.',
    why: 'Invite risk owners and managers so they can add risks, log incidents and answer follow-ups.',
    readOnly: 'Ask an Admin to invite your team.',
    helpId: 'invite-users',
    helpLabel: 'How inviting works',
  },
} satisfies Record<string, EmptyGuideText>;
