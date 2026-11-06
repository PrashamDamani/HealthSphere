import type { TokenResponse } from '../types';

type StorageKind = 'local' | 'session';

const AUTH_KEYS = ['access_token', 'refresh_token', 'user', 'auth_storage'] as const;

export function getAuthStorage(): Storage | null {
  if (sessionStorage.getItem('auth_storage') === 'session') return sessionStorage;
  if (localStorage.getItem('auth_storage') === 'local') return localStorage;
  // Migrate an existing local-storage session created by earlier versions.
  if (localStorage.getItem('access_token') && localStorage.getItem('refresh_token')) return localStorage;
  if (sessionStorage.getItem('access_token') && sessionStorage.getItem('refresh_token')) return sessionStorage;
  return null;
}

export function readAuthValue(key: typeof AUTH_KEYS[number]): string | null {
  return getAuthStorage()?.getItem(key) ?? null;
}

export function storeAuth(tokens: TokenResponse, user: unknown, rememberMe = false): void {
  clearAuthStorage();
  const kind: StorageKind = rememberMe ? 'local' : 'session';
  const storage = kind === 'local' ? localStorage : sessionStorage;
  storage.setItem('auth_storage', kind);
  storage.setItem('access_token', tokens.access_token);
  storage.setItem('refresh_token', tokens.refresh_token);
  storage.setItem('user', JSON.stringify(user));
}

export function updateStoredTokens(tokens: TokenResponse): void {
  const storage = getAuthStorage();
  if (!storage) return;
  storage.setItem('access_token', tokens.access_token);
  storage.setItem('refresh_token', tokens.refresh_token);
}

export function updateStoredUser(user: unknown): void {
  getAuthStorage()?.setItem('user', JSON.stringify(user));
}

export function clearAuthStorage(): void {
  for (const key of AUTH_KEYS) {
    localStorage.removeItem(key);
    sessionStorage.removeItem(key);
  }
}
