import { useState, useEffect } from 'react';
import type { Boss } from '../api/types';
import { useLang } from '../context/LanguageContext';
import './BossCard.css';

interface Props {
  boss: Boss;
  compact?: boolean;
}

function formatDuration(seconds: number): string {
  if (seconds <= 0) return '00:00:00';
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return [h, m, s].map(v => String(v).padStart(2, '0')).join(':');
}

function getStatus(boss: Boss): 'alive' | 'soon' | 'dead' | 'unknown' {
  if (!boss.last_killed_at) return 'unknown';  // нет данных об убийстве
  const s = boss.seconds_until_spawn;
  if (s === null || s <= 0) return 'alive';
  if (s < 600) return 'soon';
  return 'dead';
}

function getProgress(boss: Boss): number {
  if (!boss.last_killed_at) return 100;
  if (!boss.cooldown_seconds) return 100;
  const elapsed = Math.max(0, (Date.now() - new Date(boss.last_killed_at).getTime()) / 1000);
  return Math.min(100, (elapsed / boss.cooldown_seconds) * 100);
}

function formatCooldown(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (h > 0 && m > 0) return `${h}ч ${m}м`;
  if (h > 0) return `${h}ч`;
  return `${m}м`;
}

export default function BossCard({ boss, compact = false }: Props) {
  const { t } = useLang();
  const STATUS_LABEL = { alive: t('boss_alive'), dead: t('boss_dead'), soon: t('boss_soon'), unknown: t('boss_unknown') };
  
  const [_tick, setTick] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setTick(x => x + 1), 1000);
    return () => clearInterval(t);
  }, []);

  // Считаем локально (оффсет от server-данных)
  const serverRemaining = boss.seconds_until_spawn ?? 0;
  const serverTimestamp = boss.spawn_at ? new Date(boss.spawn_at).getTime() : null;
  const remaining = serverTimestamp
    ? Math.max(0, Math.ceil((serverTimestamp - Date.now()) / 1000))
    : serverRemaining;

  const status = getStatus({ ...boss, seconds_until_spawn: remaining });
  const progress = getProgress(boss);

  if (compact) {
    return (
      <div className={`boss-card-compact glass boss-status-${status}`}>
        <span className="boss-card-compact-icon">💀</span>
        <div className="boss-card-compact-info">
          <span className="boss-card-compact-name">{boss.name}</span>
          <span className={`boss-card-compact-time boss-time-${status}`}>
            {status === 'alive' ? `🟢 ${t('boss_alive')}!`
              : status === 'unknown' ? `❓ ${t('boss_unknown')}`
              : formatDuration(remaining)}
          </span>
        </div>
        <span className={`badge badge-${status}`}>{STATUS_LABEL[status]}</span>
      </div>
    );
  }

  return (
    <div className={`boss-card glass boss-status-${status}`}>
      <div className="boss-card-header">
        <div className={`boss-card-icon-wrap boss-icon-${status}`}>
          <span className="boss-card-icon">💀</span>
        </div>
        <div className="boss-card-info">
          <h3 className="boss-card-name">{boss.name}</h3>
          <span className={`badge badge-${status}`}>{STATUS_LABEL[status]}</span>
        </div>
      </div>

      <div className="boss-card-timer">
        {status === 'alive' ? (
          <div className="boss-alive-text">
            <span className="boss-alive-pulse">●</span>
            {t('boss_alive')}!
          </div>
        ) : status === 'unknown' ? (
          <div className="boss-nodata-text">
            <span style={{ opacity: 0.5 }}>❓</span>
            {t('boss_unknown')}
          </div>
        ) : (
          <>
            <div className={`boss-countdown mono boss-time-${status}`}>
              {formatDuration(remaining)}
            </div>
            <div className="boss-cd-label">{t('boss_respawn')}</div>
          </>
        )}
      </div>

      <div className="boss-progress-wrap">
        <div className="boss-progress-bar">
          <div className={`boss-progress-fill boss-fill-${status}`}
            style={{ width: `${progress}%` }} />
        </div>
        <div className="boss-progress-labels">
          <span className="boss-progress-text">КД: {formatCooldown(boss.cooldown_seconds)}</span>
          <span className="boss-progress-text">{Math.max(0, Math.floor(progress))}%</span>
        </div>
      </div>
    </div>
  );
}
