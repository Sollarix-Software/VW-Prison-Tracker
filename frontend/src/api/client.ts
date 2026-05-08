import type {
  Boss, PlayerActivity, CatacombRecord, CatacombType,
  TokenOut, UserOut, FactionCapture, FactionStats,
  Subscription, TgGroupChat, GroupSubscription,
} from './types';

// В dev-режиме Vite проксирует /api → бэкенд (см. vite.config.ts)
// В проде nginx проксирует /api → backend:8000
const BASE = '/api';

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const token = localStorage.getItem('auth_token');
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...init?.headers,
  };
  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail?.detail ?? `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

// ──────────────────────────────────────────────
const noBody = (method: string) => ({ method });

// ── Bosses ────────────────────────────────────────────────────────────────────
export const getBosses = (): Promise<Boss[]> =>
  req<Boss[]>('/bosses');

// ── Players ───────────────────────────────────────────────────────────────────
export const getActivePlayers = (limit = 50): Promise<PlayerActivity[]> =>
  req<PlayerActivity[]>(`/players/active?limit=${limit}`);

// ── Catacombs ─────────────────────────────────────────────────────────────────
export const getCatacombTypes = (): Promise<CatacombType[]> =>
  req<CatacombType[]>('/catacombs/types');

export const getCatacombRecords = (type?: string, limit = 100): Promise<CatacombRecord[]> => {
  const params = new URLSearchParams();
  if (type) params.set('type', type);
  params.set('limit', String(limit));
  return req<CatacombRecord[]>(`/catacombs/records?${params}`);
};

// ── Auth ──────────────────────────────────────────────────────────────────────
export const login = (vime_token: string): Promise<TokenOut> =>
  req<TokenOut>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ vime_token }),
  });

export const getMe = (): Promise<UserOut> =>
  req<UserOut>('/auth/me');

export const requestTgCode = (): Promise<{ code: string; expires_in: number; instruction: string }> =>
  req('/auth/tg-code', { method: 'POST' });

export const deleteAccount = (): Promise<{ ok: boolean }> =>
  req('/auth/me', noBody('DELETE'));

// ── Personal Subscriptions ────────────────────────────────────────────────────
export const getSubscriptions = (): Promise<Subscription[]> =>
  req<Subscription[]>('/settings/subscriptions');

export const upsertSubscription = (
  boss_id: number,
  notify_before_min: number,
  notify_when: string,
): Promise<Subscription> =>
  req<Subscription>('/settings/subscriptions', {
    method: 'POST',
    body: JSON.stringify({ boss_id, notify_before_min, notify_when }),
  });

export const deleteSubscription = (boss_id: number): Promise<{ ok: boolean }> =>
  req(`/settings/subscriptions/${boss_id}`, noBody('DELETE'));

// ── Group Chats ───────────────────────────────────────────────────────────────
export const getGroups = (): Promise<TgGroupChat[]> =>
  req<TgGroupChat[]>('/settings/groups');

export const updateGroup = (
  id: number,
  patch: { notify_mode?: string; notify_before_min?: number },
): Promise<TgGroupChat> =>
  req<TgGroupChat>(`/settings/groups/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });

export const deleteGroup = (id: number): Promise<{ ok: boolean }> =>
  req(`/settings/groups/${id}`, noBody('DELETE'));

export const getGroupSubscriptions = (groupId: number): Promise<GroupSubscription[]> =>
  req<GroupSubscription[]>(`/settings/groups/${groupId}/subscriptions`);

export const upsertGroupSubscription = (
  groupId: number,
  body: { boss_id: number; enabled: boolean; notify_before_min: number; thread_id?: number | null },
): Promise<GroupSubscription> =>
  req<GroupSubscription>(`/settings/groups/${groupId}/subscriptions`, {
    method: 'POST',
    body: JSON.stringify(body),
  });

export const deleteGroupSubscription = (
  groupId: number,
  boss_id: number,
): Promise<{ ok: boolean }> =>
  req(`/settings/groups/${groupId}/subscriptions/${boss_id}`, noBody('DELETE'));

// ── Factions ──────────────────────────────────────────────────────────────────
export const getFactionCaptures = (faction?: string, limit = 100): Promise<FactionCapture[]> => {
  const p = new URLSearchParams();
  if (faction) p.set('faction', faction);
  p.set('limit', String(limit));
  return req<FactionCapture[]>(`/factions/captures?${p}`);
};

export const getFactionStats = (): Promise<FactionStats[]> =>
  req<FactionStats[]>('/factions/stats');

export const getFactionPoints = (): Promise<string[]> =>
  req<string[]>('/factions/points');

export const getFactionCurrent = (): Promise<FactionCapture[]> =>
  req<FactionCapture[]>('/factions/current');
