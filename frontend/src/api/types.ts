// Зеркало Pydantic-схем бэкенда

export interface Boss {
  id: number;
  name: string;
  cooldown_seconds: number;
  last_killed_at: string | null;   // ISO datetime
  spawn_at: string | null;
  seconds_until_spawn: number | null;
}

export interface PlayerActivity {
  player_name: string;
  message_count: number;
  last_seen_at: string;            // ISO datetime
  last_message: string | null;
}

export interface CatacombType {
  id: number;
  name: string;
  display_name: string;
  color: string;
}

export interface CatacombRecord {
  player_name: string;
  duration_sec: number;
  finished_at: string;             // ISO datetime
  catacomb_type: CatacombType;
}

export interface TokenOut {
  access_token: string;
  token_type: string;
}

export interface UserOut {
  id: number;
  vime_id: number;
  vime_username: string;
  vime_rank: string | null;
  tg_id: number | null;
  tg_username: string | null;
}

export interface Subscription {
  boss_id: number;
  boss_name: string;
  notify_before_min: number;
  notify_when: 'always' | 'offline_only' | 'online_only';
  enabled: boolean;
}

export interface TgGroupChat {
  id: number;
  chat_id: number;
  chat_title: string;
  chat_username: string | null;
  notify_mode: 'simple' | 'detailed';
  notify_before_min: number;
  is_active: boolean;
  created_at: string;
}

export interface GroupSubscription {
  id: number;
  boss_id: number;
  boss_name: string;
  enabled: boolean;
  notify_before_min: number;
  thread_id: number | null;
}

export interface FactionCapture {
  id: number;
  faction_name: string;
  point_name: string;
  captured_at: string;             // ISO datetime
  duration_hours: number;
}

export interface FactionStats {
  faction_name: string;
  capture_count: number;
  last_captured_at: string | null;
}

// WebSocket события
export type WsEvent =
  | { type: 'boss_kill';        data: { boss_id: number; boss_name: string; killed_at: string; spawn_at: string } }
  | { type: 'chat_message';     data: { player_name: string; message: string; sent_at: string } }
  | { type: 'catacomb_run';     data: { player_name: string; dungeon_name: string; duration_sec: number } }
  | { type: 'faction_capture';  data: { faction_name: string; point_name: string; duration_hours: number; captured_at: string } }
  | { type: 'ping' };
