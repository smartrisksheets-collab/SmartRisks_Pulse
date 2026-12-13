// My profile: the signed-in account's own name, photo and Pulse notice record (GET /api/v1/me).
export interface Profile {
  first_name: string;
  last_name: string;
  email: string;
  avatar_url: string | null;
  notice_version: string | null;       // last accepted version, null when never accepted
  notice_accepted_at: string | null;   // ISO, server time
  notice_browser: string | null;       // "Chrome on Windows", worked out by the backend
  current_notice_version: string;
  notice_required: boolean;            // true until the current version is accepted
}
