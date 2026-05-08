/**
 * Общие утилиты для фронта.
 * Используй отсюда — не дублируй в страницах.
 */

/**
 * URL головы игрока (64x64).
 * encodeURIComponent нужен для ников с эмодзи/спецсимволами (傲, ✗ и т.д.)
 */
export function getPlayerHead(name: string): string {
  // skin.vimeworld.com не понимает не-ASCII символы (иероглифы, эмодзи и т.д.)
  // Убираем их и передаём только ASCII часть ника
  const asciiName = name.replace(/[^\x20-\x7E]/g, '').trim() || 'Steve';
  return `https://skin.vimeworld.com/helm/${encodeURIComponent(asciiName)}.png`;
}

/** URL дефолтного скина (Steve) когда скин игрока не найден */
export const FALLBACK_AVATAR = 'https://skin.vimeworld.com/helm/Steve.png';

/** Форматирует длительность в секундах → "2м 5с" / "1ч 2м" */
export function formatRunTime(sec: number): string {
  if (sec >= 3600) {
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    return m > 0 ? `${h}ч ${m}м` : `${h}ч`;
  }
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return m === 0 ? `${s}с` : `${m}м ${s}с`;
}

/** "5с назад" / "3м назад" / "2ч назад" — clamp к 0 чтобы не было отрицательных */
export function formatLastSeen(iso: string): string {
  const diff = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (diff < 60) return `${diff}с назад`;
  if (diff < 3600) return `${Math.floor(diff / 60)}м назад`;
  return `${Math.floor(diff / 3600)}ч назад`;
}
