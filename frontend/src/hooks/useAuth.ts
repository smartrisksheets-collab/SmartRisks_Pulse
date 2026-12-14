import { useAuthStore } from '../store/authStore';
import { clearCachedBrandColors } from '../utils/brand';

// The browser keeps the old page until the sign-in page arrives, which can take
// seconds on a slow network. Cover it at once (sr-boot styles live in index.html).
function showSigningOut(): void {
  if (document.getElementById('sr-signout')) return;
  const el = document.createElement('div');
  el.id = 'sr-signout';
  el.className = 'sr-boot';
  el.setAttribute('role', 'status');
  el.innerHTML = '<span class="sr-boot-spin" aria-hidden="true"></span><p>Signing you out…</p>';
  el.style.zIndex = '10000';
  document.body.appendChild(el);
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000';

export function useAuth() {
  const { token, claims, logout: clearStore } = useAuthStore();

  const isAuthenticated = !!token && !!claims;
  const hasWorkspace = !!claims?.active_tenant_id;

  // Signs out at once. The server call that revokes the refresh cookie is sent
  // with keepalive, so it finishes after the page has moved on; waiting for it
  // on a slow network left the user on the old page with no feedback.
  function logout() {
    try {
      void fetch(`${API_BASE}/api/v1/auth/logout`, { method: 'POST', credentials: 'include', keepalive: true })
        .catch(() => { /* proceed regardless */ });
    } catch { /* proceed regardless */ }
    clearStore();
    clearCachedBrandColors();
    showSigningOut();
    window.location.replace('/login');
  }

  return { token, claims, isAuthenticated, hasWorkspace, logout };
}