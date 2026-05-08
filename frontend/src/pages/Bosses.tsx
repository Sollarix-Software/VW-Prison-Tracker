import { useState, useEffect, useCallback } from 'react';
import { getBosses } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';
import type { Boss, WsEvent } from '../api/types';
import { useLang } from '../context/LanguageContext';
import BossCard from '../components/BossCard';
import './Bosses.css';

export default function Bosses() {
  const { t } = useLang();
  const [bosses, setBosses] = useState<Boss[]>([]);
  const [loading, setLoading] = useState(true);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);

  const fetchBosses = useCallback(async () => {
    const data = await getBosses();
    setBosses(data);
    setLastUpdate(new Date());
  }, []);

  useEffect(() => {
    fetchBosses().finally(() => setLoading(false));
  }, [fetchBosses]);

  useWebSocket({
    onMessage: (e: WsEvent) => {
      if (e.type === 'boss_kill') {
        fetchBosses();
      }
    },
  });

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">💀 {t('bosses_title')}</h1>
          <p className="page-desc"></p>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 8 }}>
          <div className="bosses-legend">
            <span className="badge badge-alive">● {t('boss_alive')}</span>
            <span className="badge badge-soon">● {t('boss_soon')}</span>
            <span className="badge badge-dead">● {t('boss_dead')}</span>
          </div>
          {lastUpdate && (
            <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
              обновлено {lastUpdate.toLocaleTimeString('ru-RU')}
            </span>
          )}
        </div>
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <div className="loader-ring" />
        </div>
      ) : bosses.length === 0 ? (
        <div className="boss-note glass">
          <span className="boss-note-icon">ℹ️</span>
          <span>{t('boss_unknown')}</span>
        </div>
      ) : (
        <div className="grid-3">
          {bosses.map((boss, i) => (
            <div key={boss.id} style={{ animationDelay: `${i * 0.07}s` }} className="animate-fade-in">
              <BossCard boss={boss} />
            </div>
          ))}
        </div>
      )}

    </div>
  );
}
