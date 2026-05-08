import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { getBosses, getActivePlayers, getCatacombRecords } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';
import type { Boss, PlayerActivity, CatacombRecord, WsEvent } from '../api/types';
import { getPlayerHead, FALLBACK_AVATAR, formatRunTime, formatLastSeen } from '../utils';
import { useLang } from '../context/LanguageContext';
import BossCard from '../components/BossCard';
import './Home.css';

function StatCard({ icon, label, value, sub, color }: {
  icon: string; label: string; value: string; sub?: string; color: string;
}) {
  return (
    <div className="stat-card glass" style={{ '--accent': color } as React.CSSProperties}>
      <div className="stat-card-icon">{icon}</div>
      <div className="stat-card-body">
        <div className="stat-card-value">{value}</div>
        <div className="stat-card-label">{label}</div>
        {sub && <div className="stat-card-sub">{sub}</div>}
      </div>
    </div>
  );
}

export default function Home() {
  const { t } = useLang();
  const [bosses, setBosses] = useState<Boss[]>([]);
  const [players, setPlayers] = useState<PlayerActivity[]>([]);
  const [records, setRecords] = useState<CatacombRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchAll = useCallback(async () => {
    try {
      const [b, p, r] = await Promise.all([
        getBosses(),
        getActivePlayers(5),
        getCatacombRecords(undefined, 5),
      ]);
      setBosses(b);
      setPlayers(p);
      setRecords(r);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  // Real-time: обновляем боссов при boss_kill
  useWebSocket({
    onMessage: (e: WsEvent) => {
      if (e.type === 'boss_kill') {
        getBosses().then(setBosses);
      }
      if (e.type === 'chat_message') {
        getActivePlayers(5).then(setPlayers);
      }
    },
  });

  const aliveBosses = bosses.filter(b => (b.seconds_until_spawn ?? 0) <= 0);
  const soonBosses = bosses.filter(b => {
    const s = b.seconds_until_spawn;
    return s !== null && s > 0 && s < 600;
  });
  const bestRecord = records[0];
  const topPlayer = players[0];

  if (loading) {
    return (
      <div className="page" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
        <div className="loader-ring" />
      </div>
    );
  }

  return (
    <div className="page">
      {/* Hero */}
      <div className="home-hero">
        <div className="home-hero-badge">
          <span className="live-dot" />
          <span>Prison Tracker</span>
        </div>
        <h1 className="home-hero-title">
          <span className="gradient-text-purple">VimeWorld</span>
          <br />Prison Tracker
        </h1>
        <p className="home-hero-desc">
          {t('home_subtitle')}
        </p>
        <div className="home-hero-actions">
          <Link to="/bosses" className="btn btn-primary">💀 {t('nav_bosses')}</Link>
          <Link to="/catacombs" className="btn btn-ghost">🏛️ {t('nav_catacombs')}</Link>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid-4" style={{ marginBottom: 32 }}>
        <StatCard icon="💀" label={t('stat_alive_bosses')}
          value={`${aliveBosses.length} / ${bosses.length}`} color="#10b981" />
        <StatCard icon="⚡" label={t('stat_soon_bosses')}
          value={String(soonBosses.length)} sub={t('stat_soon_sub')} color="#f59e0b" />
        <StatCard icon="💬" label={t('stat_active_chats')}
          value={String(players.length)}
          sub={topPlayer ? `${t('stat_leader')} ${topPlayer.player_name}` : '—'} color="#8b5cf6" />
        <StatCard icon="🏛️" label={t('stat_best_record')}
          value={bestRecord ? formatRunTime(bestRecord.duration_sec) : '—'}
          sub={bestRecord?.player_name} color="#06b6d4" />
      </div>

      {/* Bosses */}
      <div style={{ marginBottom: 40 }}>
        <div className="section-header">
          <h2 className="section-title"><span>💀</span> {t('home_bosses')}</h2>
          <Link to="/bosses" className="btn btn-ghost btn-sm">{t('home_open')} →</Link>
        </div>
        {bosses.length === 0 ? (
          <div className="glass" style={{ padding: 24, color: 'var(--text-muted)', textAlign: 'center' }}>
            Боссы пока не зарегистрированы — запусти Log Agent
          </div>
        ) : (
          <div className="grid-3">
            {bosses.slice(0, 3).map(boss => <BossCard key={boss.id} boss={boss} />)}
          </div>
        )}
      </div>

      {/* Bottom */}
      <div className="home-bottom">
        {/* Top chat */}
        <div>
          <div className="section-header">
            <h2 className="section-title"><span>💬</span> {t('home_players')}</h2>
            <Link to="/players" className="btn btn-ghost btn-sm">{t('home_open')} →</Link>
          </div>
          <div className="glass top-list">
            {players.length === 0 ? (
              <div style={{ padding: 20, color: 'var(--text-muted)', textAlign: 'center' }}>Нет данных</div>
            ) : players.map((p, i) => (
              <div key={p.player_name} className="top-list-row">
                <span className={`top-rank rank-${i + 1}`}>#{i + 1}</span>
                <img src={getPlayerHead(p.player_name)} alt={p.player_name}
                  className="player-head-sm"
                  onError={(e) => { (e.target as HTMLImageElement).src = FALLBACK_AVATAR; }} />
                <div className="top-list-info">
                  <span className="top-list-name">{p.player_name}</span>
                  <span className="top-list-sub">{formatLastSeen(p.last_seen_at)}</span>
                </div>
                <span className="top-list-value">{p.message_count} <span style={{ color: 'var(--text-muted)', fontSize: 11 }}>сообщ.</span></span>
              </div>
            ))}
          </div>
        </div>

        {/* Recent records */}
        <div>
          <div className="section-header">
            <h2 className="section-title"><span>🏛️</span> {t('home_catacombs')}</h2>
            <Link to="/catacombs" className="btn btn-ghost btn-sm">{t('home_open')} →</Link>
          </div>
          <div className="glass top-list">
            {records.length === 0 ? (
              <div style={{ padding: 20, color: 'var(--text-muted)', textAlign: 'center' }}>Нет данных</div>
            ) : records.map((r, i) => (
              <div key={i} className="top-list-row">
                <span className={`top-rank rank-${i + 1}`}>#{i + 1}</span>
                <img src={getPlayerHead(r.player_name)} alt={r.player_name}
                  className="player-head-sm"
                  onError={(e) => { (e.target as HTMLImageElement).src = FALLBACK_AVATAR; }} />
                <div className="top-list-info">
                  <span className="top-list-name">{r.player_name}</span>
                  <span className="top-list-sub" style={{ color: r.catacomb_type.color }}>{r.catacomb_type.display_name}</span>
                </div>
                <span className="top-list-value mono">{formatRunTime(r.duration_sec)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
