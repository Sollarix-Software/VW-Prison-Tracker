import { useState, useEffect, useCallback } from 'react';
import { getFactionCaptures, getFactionStats, getFactionCurrent } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';
import type { FactionCapture, FactionStats, WsEvent } from '../api/types';
import { formatLastSeen } from '../utils';
import { useLang } from '../context/LanguageContext';
import './Factions.css';

// Цвета фракций
const FACTION_COLORS: Record<string, string> = {
  'Афро':    '#8b4513',
  'Белых':   '#e2e8f0',
  'Азиатов': '#f59e0b',
  'Мексов':  '#10b981',
  'Латиносов': '#ef4444',
};

const FACTION_EMOJI: Record<string, string> = {
  'Афро':    '🟤',
  'Белых':   '⬜',
  'Азиатов': '🟡',
  'Мексов':  '🟢',
  'Латиносов': '🔴',
};

function getFactionColor(name: string) {
  return FACTION_COLORS[name] ?? '#8b5cf6';
}
function getFactionEmoji(name: string) {
  return FACTION_EMOJI[name] ?? '🏴';
}

export default function Factions() {
  const { t } = useLang();
  const [captures, setCaptures] = useState<FactionCapture[]>([]);
  const [stats, setStats] = useState<FactionStats[]>([]);
  const [current, setCurrent] = useState<FactionCapture[]>([]);
  const [activeFilter, setActiveFilter] = useState<string>('all');
  const [loading, setLoading] = useState(true);

  const fetchAll = useCallback(async (faction?: string) => {
    const [caps, sts, curr] = await Promise.all([
      getFactionCaptures(faction === 'all' ? undefined : faction),
      getFactionStats(),
      getFactionCurrent(),
    ]);
    setCaptures(caps);
    setStats(sts);
    setCurrent(curr);
  }, []);

  useEffect(() => {
    fetchAll().finally(() => setLoading(false));
  }, [fetchAll]);

  useWebSocket({
    onMessage: (e: WsEvent) => {
      if (e.type === 'faction_capture') fetchAll(activeFilter);
    },
  });

  const handleFilter = (f: string) => {
    setActiveFilter(f);
    fetchAll(f === 'all' ? undefined : f);
  };

  const total = stats.reduce((s, r) => s + r.capture_count, 0);
  const allFactions = [...new Set(stats.map(s => s.faction_name))];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">🏴 {t('factions_title')}</h1>
          <p className="page-desc"></p>
        </div>
        <div className="glass factions-total-card">
          <div className="factions-total-num">{total}</div>
          <div className="factions-total-label">захватов всего</div>
        </div>
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <div className="loader-ring" />
        </div>
      ) : (
        <>
          {/* Текущий статус ключевых точек */}
          <div className="factions-current-grid">
            {['Центральная точка', 'Точка в Александрийской библиотеке', 'Точка в деревне Люфония'].map(targetPoint => {
              const cap = current.find(c => c.point_name === targetPoint);
              const nowMs = Date.now();
              const releaseAt = cap ? new Date(new Date(cap.captured_at).getTime() + cap.duration_hours * 3600000) : null;
              const active = releaseAt && releaseAt.getTime() > nowMs;
              const factionName = cap ? cap.faction_name : 'Свободна';
              const color = active ? getFactionColor(factionName) : '#90a4ae';
              
              // Короткое имя для UI
              let shortName = targetPoint;
              if (targetPoint.includes('Александрийской')) shortName = 'Александрийская библиотека';
              if (targetPoint.includes('Люфония') || targetPoint.includes('Люфонии')) shortName = 'Деревня Люфония';

              return (
                <div key={targetPoint} className="glass factions-current-card" style={{ '--faction-color': color } as React.CSSProperties}>
                  <div className="factions-current-point">{shortName}</div>
                  {cap && active ? (
                    <>
                      <div className="factions-current-owner">
                        {getFactionEmoji(factionName)} {factionName}
                      </div>
                      <div className="factions-current-dur">
                        до {releaseAt.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    </>
                  ) : (
                    <div className="factions-current-owner free">
                      🏳️ Ничья
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Статистика фракций — карточки */}
          {stats.length > 0 && (
            <div className="factions-stats-grid">
              {stats.map((s, i) => {
                const pct = total > 0 ? Math.round((s.capture_count / total) * 100) : 0;
                const color = getFactionColor(s.faction_name);
                return (
                  <div key={s.faction_name}
                    className={`glass factions-stat-card ${activeFilter === s.faction_name ? 'active' : ''}`}
                    onClick={() => handleFilter(activeFilter === s.faction_name ? 'all' : s.faction_name)}
                    style={{ '--faction-color': color } as React.CSSProperties}>
                    <div className="factions-stat-rank">#{i + 1}</div>
                    <div className="factions-stat-emoji">{getFactionEmoji(s.faction_name)}</div>
                    <div className="factions-stat-name">{s.faction_name}</div>
                    <div className="factions-stat-count">{s.capture_count}</div>
                    <div className="factions-stat-label">захватов</div>
                    <div className="factions-stat-bar">
                      <div className="factions-stat-bar-fill" style={{ width: `${pct}%` }} />
                    </div>
                    <div className="factions-stat-pct">{pct}%</div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Фильтр-таблетки */}
          <div className="factions-filter">
            <button
              className={`factions-pill ${activeFilter === 'all' ? 'active' : ''}`}
              onClick={() => handleFilter('all')}>
              🌐 Все
            </button>
            {allFactions.map(f => (
              <button key={f}
                className={`factions-pill ${activeFilter === f ? 'active' : ''}`}
                onClick={() => handleFilter(f)}
                style={{ '--faction-color': getFactionColor(f) } as React.CSSProperties}>
                {getFactionEmoji(f)} {f}
              </button>
            ))}
          </div>

          {/* Лента захватов */}
          {captures.length === 0 ? (
            <div className="glass" style={{ padding: 32, textAlign: 'center', color: 'var(--text-muted)' }}>
              Нет данных. Запусти Log Agent — захваты появятся автоматически.
            </div>
          ) : (
            <div className="glass factions-feed">
              {captures.map((c, i) => {
                const color = getFactionColor(c.faction_name);
                const releaseAt = new Date(new Date(c.captured_at).getTime() + c.duration_hours * 3600000);
                const nowMs = Date.now();
                const active = releaseAt.getTime() > nowMs;
                return (
                  <div key={c.id} className="factions-feed-row"
                    style={{ animationDelay: `${i * 0.03}s` }}>
                    <div className="factions-feed-faction"
                      style={{ '--faction-color': color } as React.CSSProperties}>
                      <span className="factions-feed-dot" />
                      <span className="factions-feed-name">{getFactionEmoji(c.faction_name)} {c.faction_name}</span>
                    </div>
                    <div className="factions-feed-point">{c.point_name}</div>
                    <div className="factions-feed-dur">на {c.duration_hours}ч</div>
                    <div className={`badge ${active ? 'badge-alive' : 'badge-dead'}`}>
                      {active ? 'Активен' : 'Истёк'}
                    </div>
                    <div className="factions-feed-time">{formatLastSeen(c.captured_at)}</div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}
