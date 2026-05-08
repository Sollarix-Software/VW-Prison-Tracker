import { useState, useEffect, useCallback } from 'react';
import { getCatacombRecords, getCatacombTypes } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';
import type { CatacombRecord, CatacombType, WsEvent } from '../api/types';
import { getPlayerHead, FALLBACK_AVATAR, formatRunTime } from '../utils';
import { useLang } from '../context/LanguageContext';
import './Catacombs.css';

export default function Catacombs() {
  const { t } = useLang();
  const [records, setRecords] = useState<CatacombRecord[]>([]);
  const [types, setTypes] = useState<CatacombType[]>([]);
  const [activeType, setActiveType] = useState<string>('all');
  const [loading, setLoading] = useState(true);

  const fetchTypes = useCallback(async () => {
    const data = await getCatacombTypes();
    setTypes(data);
  }, []);

  const fetchRecords = useCallback(async (typeName?: string) => {
    const data = await getCatacombRecords(typeName, 100);
    setRecords(data);
  }, []);

  useEffect(() => {
    Promise.all([fetchTypes(), fetchRecords()]).finally(() => setLoading(false));
  }, [fetchTypes, fetchRecords]);

  // Real-time: новый рекорд — обновляем таблицу
  useWebSocket({
    onMessage: (e: WsEvent) => {
      if (e.type === 'catacomb_run') {
        fetchTypes();
        fetchRecords(activeType === 'all' ? undefined : activeType);
      }
    },
  });

  const handleTypeChange = (typeName: string) => {
    setActiveType(typeName);
    fetchRecords(typeName === 'all' ? undefined : typeName);
  };

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">🏛️ {t('cata_title')}</h1>
          <p className="page-desc"></p>
        </div>
      </div>

      {/* Type filter tabs */}
      <div className="cat-tabs">
        <button className={`cat-tab ${activeType === 'all' ? 'active' : ''}`}
          onClick={() => handleTypeChange('all')}>
          🌐 Все
        </button>
        {types.map(t => (
          <button key={t.id}
            className={`cat-tab ${activeType === t.name ? 'active' : ''}`}
            onClick={() => handleTypeChange(t.name)}
            style={{ '--tab-color': t.color } as React.CSSProperties}>
            {t.display_name}
          </button>
        ))}
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <div className="loader-ring" />
        </div>
      ) : records.length === 0 ? (
        <div className="glass" style={{ padding: 32, textAlign: 'center', color: 'var(--text-muted)' }}>
          Нет рекордов. Запусти Log Agent — рекорды появятся автоматически.
        </div>
      ) : (
        <div className="glass cat-table">
          <div className="cat-table-head">
            <span>#</span>
            <span>{t('cata_player')}</span>
            <span>{t('cata_type')}</span>
            <span>{t('cata_time')}</span>
            <span></span>
          </div>
          {records.map((r, i) => {
            const isTop3 = i < 3;
            return (
              <div key={i} className={`cat-table-row ${isTop3 ? 'cat-row-top' : ''}`}
                style={{ animationDelay: `${i * 0.05}s` }}>
                <span className={`top-rank rank-${i + 1}`}>#{i + 1}</span>

                <div className="cat-player-cell">
                  <img src={getPlayerHead(r.player_name)} alt={r.player_name}
                    className="player-head-sm"
                    onError={(e) => { (e.target as HTMLImageElement).src = FALLBACK_AVATAR; }} />
                  <span className="cat-player-name">{r.player_name}</span>
                </div>

                <div className="cat-type-cell">
                  <span className="cat-type-name"
                    style={{ color: r.catacomb_type.color }}>
                    {r.catacomb_type.display_name}
                  </span>
                </div>

                <div className={`cat-time mono ${i === 0 ? 'cat-time-first' : ''}`}>
                  {i === 0 && <span className="cat-crown">👑</span>}
                  {formatRunTime(r.duration_sec)}
                </div>

                <span className="cat-date">
                  {new Date(r.finished_at).toLocaleDateString('ru-RU', {
                    day: '2-digit', month: '2-digit',
                    hour: '2-digit', minute: '2-digit',
                  })}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
