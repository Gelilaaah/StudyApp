// Session helpers. The token is kept in two places:
//   - localStorage: read by the API client to send "Authorization: Bearer ..."
//   - a cookie named "token": read by src/proxy.ts to protect /dashboard routes
//     on the server before the page is even rendered.
//
// When you build the real backend, the best setup is for the backend to set the
// cookie itself as HttpOnly + Secure. Then setSession only needs to store the user.

import type { UserProfile } from "./types";

const TOKEN_KEY = "studyflow_token";
const USER_KEY = "user";
const COOKIE_MAX_AGE = 60 * 60 * 24 * 7; // 7 days

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

// True when the session cookie exists. This is the same signal the server
// checks, so the client guard and the server guard can never disagree.
export function hasSession(): boolean {
  if (typeof document === "undefined") return false;
  return document.cookie.split("; ").some((c) => c.startsWith(`${TOKEN_KEY}=`) && c.length > TOKEN_KEY.length + 1);
}

export function getStoredUser(): UserProfile | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as UserProfile) : null;
  } catch {
    return null;
  }
}

export function setSession(token: string, user: UserProfile) {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
    window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  } catch {}
  document.cookie = `${TOKEN_KEY}=${encodeURIComponent(token)}; path=/; max-age=${COOKIE_MAX_AGE}; SameSite=Lax`;
}

export function clearSession() {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
  } catch {}
  document.cookie = `${TOKEN_KEY}=; path=/; max-age=0; SameSite=Lax`;
}
