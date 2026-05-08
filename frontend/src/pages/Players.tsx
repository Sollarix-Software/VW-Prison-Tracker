import { useState, useEffect, useCallback } from 'react';
import { getActivePlayers } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';
import type { PlayerActivity, WsEvent } from '../api/types';
import { getPlayerHead, FALLBACK_AVATAR, formatLastSeen } from '../utils';
import { useLang } from '../context/LanguageContext';
import './Players.css';

export default function Players() {
  const { t } = useLang();
  const [players, setPlayers] = useState<PlayerActivity[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchPlayers = useCallback(async () => {
    const data = await getActivePlayers(50);
    setPlayers(data);
  }, []);

  useEffect(() => { fetchPlayers().finally(() => setLoading(false)); }, [fetchPlayers]);

  // Real-time: при каждом новом сообщении обновляем список
  useWebSocket({
    onMessage: (e: WsEvent) => {
      if (e.type === 'chat_message') fetchPlayers();
    },
  });

  const max = players[0]?.message_count ?? 1;
  const top3 = players.slice(0, 3);

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">💬 {t('players_title')}</h1>
          <p className="page-desc"></p>
        </div>
        <div className="glass players-total-card">
          <div className="players-total-num">{players.length}</div>
          <div className="players-total-label">игроков замечено</div>
        </div>
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <div className="loader-ring" />
        </div>
      ) : players.length === 0 ? (
        <div className="glass" style={{ padding: 32, textAlign: 'center', color: 'var(--text-muted)' }}>
          Пока нет данных о чате. Запусти Log Agent.
        </div>
      ) : (
        <>
          {/* Podium top-3 */}
          {top3.length >= 3 && (
            <div className="podium">
              {([1, 0, 2] as const).map((idx, podiumPos) => {
                const p = top3[idx];
                if (!p) return null;
                const heights = ['140px', '180px', '110px'];
                const labels = ['🥈 2 место', '🥇 1 место', '🥉 3 место'];
                return (
                  <div key={p.player_name} className="podium-slot"
                    style={{ '--h': heights[podiumPos] } as React.CSSProperties}>
                    <img src={getPlayerHead(p.player_name)} alt={p.player_name}
                      className="podium-head"
                      onError={(e) => { (e.target as HTMLImageElement).src = FALLBACK_AVATAR; }} />
                    <div className="podium-name">{p.player_name}</div>
                    <div className="podium-count">{p.message_count} <span>{t('players_msgs')}</span></div>
                    <div className="podium-bar" style={{ '--h': heights[podiumPos] } as React.CSSProperties}>
                      <div className="podium-label">{labels[podiumPos]}</div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Full table */}
          <div className="glass players-table">
            <div className="players-table-head">
              <span>#</span>
              <span>{t('cata_player')}</span>
              <span></span>
              <span>{t('players_msgs')}</span>
              <span>{t('players_last')}</span>
            </div>
            {players.map((p, i) => (
              <div key={p.player_name} className="players-table-row"
                style={{ animationDelay: `${i * 0.04}s` }}>
                <span className={`top-rank rank-${i + 1}`}>#{i + 1}</span>
                <div className="players-player-cell">
                  <img src={getPlayerHead(p.player_name)} alt={p.player_name}
                    className="player-head-sm"
                    onError={(e) => { (e.target as HTMLImageElement).src = FALLBACK_AVATAR; }} />
                  <div>
                    <div className="players-name">{p.player_name}</div>
                    {p.last_message && (
                      <div className="players-level" style={{ maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {p.last_message}
                      </div>
                    )}
                  </div>
                </div>
                <div className="players-bar-cell">
                  <div className="players-bar-track">
                    <div className="players-bar-fill"
                      style={{ width: `${(p.message_count / max) * 100}%` }} />
                  </div>
                </div>
                <span className="players-count mono">{p.message_count}</span>
                <span className="players-last">{formatLastSeen(p.last_seen_at)}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
