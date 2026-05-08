import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useLang } from '../context/LanguageContext';
import {
  getBosses, requestTgCode,
  getSubscriptions, upsertSubscription, deleteSubscription,
  getGroups, updateGroup, deleteGroup,
  getGroupSubscriptions, upsertGroupSubscription,
  deleteAccount,
} from '../api/client';
import type { Boss, Subscription, TgGroupChat, GroupSubscription } from '../api/types';
import './Dashboard.css';



// ──── Helpers ────────────────────────────────────────────────────────────────

function RankBadge({ rank }: { rank: string | null }) {
  if (!rank) return null;
  const colors: Record<string, string> = {
    ADMIN: '#e53935', MODER: '#7e57c2', HELPER: '#42a5f5',
    PREMIUM: '#ffd54f', VIP: '#66bb6a', ULTRA: '#26c6da',
    YOUTUBER: '#ef5350', MUTED: '#90a4ae', DEFAULT: '#90a4ae',
  };
  const color = colors[rank.toUpperCase()] ?? colors.DEFAULT;
  return <span className="dash-rank" style={{ color, borderColor: color }}>{rank}</span>;
}

// ──── Dashboard ──────────────────────────────────────────────────────────────

export default function Dashboard() {
  const { user, logout, fetchMe, getToken } = useAuth();
  const { t } = useLang();
  const navigate = useNavigate();

  const notifyWhenLabels: Record<string, {label: string, icon: string}> = {
    always: { label: t('always'), icon: '🌐' },
    offline_only: { label: t('offline'), icon: '😴' },
    online_only: { label: t('online'), icon: '🎮' },
  };

  const [bosses, setBosses] = useState<Boss[]>([]);
  const [subs, setSubs] = useState<Subscription[]>([]);
  const [groups, setGroups] = useState<TgGroupChat[]>([]);
  const [tgCode, setTgCode] = useState<{ code: string; instruction: string } | null>(null);
  const [tgCodeLoading, setTgCodeLoading] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saveStatus, setSaveStatus] = useState<Record<number, 'saving' | 'ok' | 'err'>>({});

  // Редактируемые подписки (local state)
  const [editSubs, setEditSubs] = useState<Record<number, Subscription>>({});
  // Редактируемые настройки групп
  const [editGroups, setEditGroups] = useState<Record<number, { notify_before_min: number; notify_mode: 'simple' | 'detailed' }>>({});
  const [groupSubs, setGroupSubs] = useState<Record<number, GroupSubscription[]>>({});
  const [expandedGroup, setExpandedGroup] = useState<number | null>(null);

  // ── Загрузка данных ──────────────────────────────────────────────────────

  const load = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    try {
      const [b, s, g] = await Promise.all([
        getBosses(),
        user.tg_id ? getSubscriptions() : Promise.resolve([]),
        user.tg_id ? getGroups() : Promise.resolve([]),
      ]);
      setBosses(b);
      setSubs(s);
      setGroups(g);
      // Инициализируем локальный стейт
      const subsMap: Record<number, Subscription> = {};
      for (const sub of s) subsMap[sub.boss_id] = { ...sub };
      setEditSubs(subsMap);
      const groupsMap: Record<number, { notify_before_min: number; notify_mode: 'simple' | 'detailed' }> = {};
      for (const gr of g) groupsMap[gr.id] = { notify_before_min: gr.notify_before_min, notify_mode: gr.notify_mode };
      setEditGroups(groupsMap);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return; }
    load();
  }, [user, load, navigate, getToken]);

  // ── TG Привязка ──────────────────────────────────────────────────────────

  const handleRequestTgCode = async () => {
    setTgCodeLoading(true);
    try {
      const res = await requestTgCode();
      setTgCode({ code: res.code, instruction: res.instruction });
    } catch (e: unknown) {
      alert('Ошибка: ' + (e instanceof Error ? e.message : e));
    } finally {
      setTgCodeLoading(false);
    }
  };

  const handleRefreshMe = async () => {
    await fetchMe();
    setTgCode(null);
    await load();
  };

  // ── Личные подписки ──────────────────────────────────────────────────────

  const handleSubToggle = async (boss: Boss) => {
    const existing = subs.find(s => s.boss_id === boss.id);
    try {
      if (existing) {
        await deleteSubscription(boss.id);
        setSubs(prev => prev.filter(s => s.boss_id !== boss.id));
        setEditSubs(prev => { const n = { ...prev }; delete n[boss.id]; return n; });
      } else {
        const newSub = await upsertSubscription(boss.id, 10, 'always');
        setSubs(prev => [...prev, newSub]);
        setEditSubs(prev => ({ ...prev, [boss.id]: newSub }));
      }
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  const handleSubSave = async (bossId: number) => {
    const edit = editSubs[bossId];
    if (!edit) return;
    setSaveStatus(p => ({ ...p, [bossId]: 'saving' }));
    try {
      await upsertSubscription(bossId, edit.notify_before_min, edit.notify_when);
      setSaveStatus(p => ({ ...p, [bossId]: 'ok' }));
      setTimeout(() => setSaveStatus(p => { const n = { ...p }; delete n[bossId]; return n; }), 1500);
    } catch {
      setSaveStatus(p => ({ ...p, [bossId]: 'err' }));
    }
  };

  // ── Группы ───────────────────────────────────────────────────────────────

  const handleGroupModeToggle = async (group: TgGroupChat) => {
    const newMode = group.notify_mode === 'simple' ? 'detailed' : 'simple';
    try {
      const updated = await updateGroup(group.id, { notify_mode: newMode });
      setGroups(prev => prev.map(g => g.id === group.id ? updated : g));
      setEditGroups(prev => ({ ...prev, [group.id]: { ...prev[group.id], notify_mode: newMode } }));
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  const handleGroupSave = async (group: TgGroupChat) => {
    const edit = editGroups[group.id];
    if (!edit) return;
    try {
      await updateGroup(group.id, { notify_before_min: edit.notify_before_min });
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  const handleDeleteGroup = async (id: number) => {
    if (!confirm('Удалить группу?')) return;
    try {
      await deleteGroup(id);
      setGroups(prev => prev.filter(g => g.id !== id));
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  const handleExpandGroup = async (group: TgGroupChat) => {
    if (expandedGroup === group.id) { setExpandedGroup(null); return; }
    setExpandedGroup(group.id);
    if (group.notify_mode === 'detailed' && !groupSubs[group.id]) {
      const gs = await getGroupSubscriptions(group.id);
      setGroupSubs(prev => ({ ...prev, [group.id]: gs }));
    }
  };

  const handleGroupSubToggle = async (group: TgGroupChat, boss: Boss) => {
    const existing = groupSubs[group.id]?.find(s => s.boss_id === boss.id);
    try {
      if (existing) {
        const updated = await upsertGroupSubscription(group.id, {
          boss_id: boss.id, enabled: !existing.enabled,
          notify_before_min: existing.notify_before_min, thread_id: existing.thread_id,
        });
        setGroupSubs(prev => ({ ...prev, [group.id]: prev[group.id].map(s => s.boss_id === boss.id ? updated : s) }));
      } else {
        const newGs = await upsertGroupSubscription(group.id, {
          boss_id: boss.id, enabled: true, notify_before_min: 10, thread_id: null,
        });
        setGroupSubs(prev => ({ ...prev, [group.id]: [...(prev[group.id] || []), newGs] }));
      }
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  const handleGroupSubSave = async (group: TgGroupChat, gs: GroupSubscription, patch: Partial<GroupSubscription>) => {
    try {
      const updated = await upsertGroupSubscription(group.id, {
        boss_id: gs.boss_id, enabled: patch.enabled ?? gs.enabled,
        notify_before_min: patch.notify_before_min ?? gs.notify_before_min,
        thread_id: patch.thread_id !== undefined ? patch.thread_id : gs.thread_id,
      });
      setGroupSubs(prev => ({ ...prev, [group.id]: prev[group.id].map(s => s.boss_id === gs.boss_id ? updated : s) }));
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  // ── Удаление аккаунта ────────────────────────────────────────────────────

  const handleDeleteAccount = async () => {
    try {
      await deleteAccount();
      logout();
      navigate('/');
    } catch (e: unknown) { alert('Ошибка: ' + (e instanceof Error ? e.message : e)); }
  };

  // ── Render ───────────────────────────────────────────────────────────────

  if (!getToken()) return null;

  if (loading) return (
    <div className="dash-loading">
      <div className="dash-spinner" />
      <span>{t('dash_loading')}</span>
    </div>
  );

  return (
    <div className="dash-page">
      <div className="dash-container">
        <h1 className="dash-title">{t('dash_title')}</h1>

        {/* ── Профиль ───────────────────────────────────────────── */}
        <section className="dash-section glass">
          <h2 className="dash-section-title">👤 {t('dash_profile')}</h2>
          {user ? (
            <div className="dash-profile">
              <img
                className="dash-avatar"
                src={`https://skin.vimeworld.com/helm/${user.vime_username}.png`}
                alt={user.vime_username}
                onError={e => { (e.target as HTMLImageElement).style.opacity = '0.3'; }}
              />
              <div className="dash-profile-info">
                <div className="dash-username">
                  {user.vime_username}
                  <RankBadge rank={user.vime_rank} />
                </div>
                <div className="dash-meta">ID: {user.vime_id}</div>
              </div>
            </div>
          ) : (
            <div className="dash-empty">Загрузка профиля...</div>
          )}
        </section>

        {/* ── Telegram ──────────────────────────────────────────── */}
        <section className="dash-section glass">
          <h2 className="dash-section-title">✈️ {t('dash_telegram')}</h2>
          {user?.tg_id ? (
            <div className="dash-tg-linked">
              <span className="dash-tg-ok">{t('dash_tg_linked')}</span>
              <div className="dash-meta">
                {user.tg_username ? `@${user.tg_username}` : `ID: ${user.tg_id}`}
              </div>
              <button className="btn btn-ghost dash-btn-sm" onClick={handleRefreshMe}>
                {t('refresh')}
              </button>
            </div>
          ) : (
            <div className="dash-tg-unlinked">
              <p className="dash-hint">Привяжи Telegram чтобы получать уведомления о боссах</p>
              {tgCode ? (
                <div className="dash-tg-code-box">
                  <div className="dash-tg-code">{tgCode.code}</div>
                  <div className="dash-tg-instruction">{tgCode.instruction}</div>
                  <button className="btn btn-ghost dash-btn-sm" onClick={handleRefreshMe}>
                    ✅ Готово, проверить
                  </button>
                </div>
              ) : (
                <button
                  className="btn btn-primary"
                  onClick={handleRequestTgCode}
                  disabled={tgCodeLoading}
                >
                  {tgCodeLoading ? t('loading') : t('dash_tg_link')}
                </button>
              )}
            </div>
          )}
        </section>

        {/* ── Личные уведомления ────────────────────────────────── */}
        <section className="dash-section glass">
          <h2 className="dash-section-title">🔔 {t('dash_notify')}</h2>
          {!user?.tg_id ? (
            <div className="dash-empty dash-warn">⚠️ Сначала привяжи Telegram</div>
          ) : (
            <div className="dash-subs-table">
              <div className="dash-subs-header">
                <span>Босс</span>
                <span>Вкл</span>
                <span>За (мин)</span>
                <span>Когда</span>
                <span></span>
              </div>
              {bosses.map(boss => {
                const sub = subs.find(s => s.boss_id === boss.id);
                const edit = editSubs[boss.id];
                const st = saveStatus[boss.id];
                return (
                  <div key={boss.id} className={`dash-subs-row ${sub ? 'active' : ''}`}>
                    <span className="dash-boss-name">{boss.name}</span>
                    <span>
                      <button
                        className={`dash-toggle ${sub ? 'on' : 'off'}`}
                        onClick={() => handleSubToggle(boss)}
                        title={sub ? 'Отписаться' : 'Подписаться'}
                      >
                        {sub ? '●' : '○'}
                      </button>
                    </span>
                    <span>
                      {sub && edit ? (
                        <input
                          type="number" min={1} max={120}
                          className="dash-min-input"
                          value={edit.notify_before_min}
                          onChange={e => setEditSubs(p => ({
                            ...p, [boss.id]: { ...p[boss.id], notify_before_min: +e.target.value }
                          }))}
                        />
                      ) : '—'}
                    </span>
                    <span>
                      {sub && edit ? (
                        <select
                          className="dash-select"
                          value={edit.notify_when}
                          onChange={e => setEditSubs(p => ({
                            ...p, [boss.id]: { ...p[boss.id], notify_when: e.target.value as Subscription['notify_when'] }
                          }))}
                        >
                          {Object.entries(notifyWhenLabels).map(([k, v]) => (
                            <option key={k} value={k}>{v.icon} {v.label}</option>
                          ))}
                        </select>
                      ) : '—'}
                    </span>
                    <span>
                      {sub && (
                        <button
                          className={`btn btn-sm ${st === 'ok' ? 'btn-success' : st === 'err' ? 'btn-danger' : 'btn-ghost'}`}
                          onClick={() => handleSubSave(boss.id)}
                          disabled={st === 'saving'}
                        >
                          {st === 'saving' ? '⏳' : st === 'ok' ? '✅' : st === 'err' ? '❌' : '💾'}
                        </button>
                      )}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* ── Групповые чаты ────────────────────────────────────── */}
        <section className="dash-section glass">
          <h2 className="dash-section-title">💬 {t('dash_groups')}</h2>
          {!user?.tg_id ? (
            <div className="dash-empty dash-warn">⚠️ Сначала привяжи Telegram</div>
          ) : groups.length === 0 ? (
            <div className="dash-empty">
              <p>Нет зарегистрированных групп.</p>
              <p className="dash-hint">
                Добавь бота в свою группу Telegram как администратора,<br />
                затем напиши там <code>/register</code>
              </p>
            </div>
          ) : (
            <div className="dash-groups-list">
              {groups.map(group => {
                const edit = editGroups[group.id];
                const gs = groupSubs[group.id] || [];
                const isExpanded = expandedGroup === group.id;
                return (
                  <div key={group.id} className="dash-group-card">
                    <div className="dash-group-header">
                      <div className="dash-group-info">
                        <span className="dash-group-title">{group.chat_title}</span>
                        {group.chat_username && (
                          <span className="dash-group-username">@{group.chat_username}</span>
                        )}
                        <span className={`dash-mode-badge ${group.notify_mode}`}>
                          {group.notify_mode === 'simple' ? '⚡ Простой' : '📝 Детальный'}
                        </span>
                      </div>
                      <div className="dash-group-actions">
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => handleExpandGroup(group)}
                        >
                          {isExpanded ? '▲ Скрыть' : '▼ Настройки'}
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDeleteGroup(group.id)}
                          title="Удалить группу"
                        >
                          🗑️
                        </button>
                      </div>
                    </div>

                    {isExpanded && (
                      <div className="dash-group-body">
                        {/* Переключение режима */}
                        <div className="dash-group-mode-row">
                          <span>Режим уведомлений:</span>
                          <button
                            className={`dash-mode-switch ${group.notify_mode}`}
                            onClick={() => handleGroupModeToggle(group)}
                          >
                            {group.notify_mode === 'simple'
                              ? '⚡ Простой → переключить на 📝 Детальный'
                              : '📝 Детальный → переключить на ⚡ Простой'}
                          </button>
                        </div>

                        {group.notify_mode === 'simple' ? (
                          /* Простой режим */
                          <div className="dash-simple-settings">
                            <label className="dash-label">За сколько минут уведомлять (все боссы):</label>
                            <div className="dash-simple-row">
                              <input
                                type="number" min={1} max={120}
                                className="dash-min-input"
                                value={edit?.notify_before_min ?? 10}
                                onChange={e => setEditGroups(p => ({
                                  ...p, [group.id]: { ...p[group.id], notify_before_min: +e.target.value }
                                }))}
                              />
                              <span className="dash-label-sm">мин</span>
                                <button
                                  className="btn btn-primary btn-sm"
                                  onClick={() => handleGroupSave(group)}
                                >
                                  💾 {t('save')}
                                </button>
                            </div>
                          </div>
                        ) : (
                          /* Детальный режим */
                          <div className="dash-detailed-settings">
                            <div className="dash-subs-header">
                              <span>Босс</span>
                              <span>Вкл</span>
                              <span>За (мин)</span>
                              <span>Ветка (thread ID)</span>
                              <span></span>
                            </div>
                            {bosses.map(boss => {
                              const sub = gs.find(s => s.boss_id === boss.id);
                              return (
                                <div key={boss.id} className={`dash-subs-row ${sub?.enabled ? 'active' : ''}`}>
                                  <span className="dash-boss-name">{boss.name}</span>
                                  <span>
                                    <button
                                      className={`dash-toggle ${sub?.enabled ? 'on' : 'off'}`}
                                      onClick={() => handleGroupSubToggle(group, boss)}
                                    >
                                      {sub?.enabled ? '●' : '○'}
                                    </button>
                                  </span>
                                  <span>
                                    {sub ? (
                                      <input
                                        type="number" min={1} max={120}
                                        className="dash-min-input"
                                        value={sub.notify_before_min}
                                        onChange={e => setGroupSubs(prev => ({
                                          ...prev,
                                          [group.id]: prev[group.id].map(s =>
                                            s.boss_id === boss.id
                                              ? { ...s, notify_before_min: +e.target.value }
                                              : s
                                          ),
                                        }))}
                                      />
                                    ) : '—'}
                                  </span>
                                  <span>
                                    {sub ? (
                                      <input
                                        type="number"
                                        className="dash-thread-input"
                                        placeholder="Нет"
                                        value={sub.thread_id ?? ''}
                                        onChange={e => setGroupSubs(prev => ({
                                          ...prev,
                                          [group.id]: prev[group.id].map(s =>
                                            s.boss_id === boss.id
                                              ? { ...s, thread_id: e.target.value ? +e.target.value : null }
                                              : s
                                          ),
                                        }))}
                                      />
                                    ) : '—'}
                                  </span>
                                  <span>
                                    {sub && (
                                      <button
                                        className="btn btn-ghost btn-sm"
                                        onClick={() => handleGroupSubSave(group, sub, {
                                          notify_before_min: sub.notify_before_min,
                                          thread_id: sub.thread_id,
                                        })}
                                      >
                                        💾
                                      </button>
                                    )}
                                  </span>
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* ── Опасная зона ──────────────────────────────────────── */}
        <section className="dash-section glass dash-danger-zone">
          <h2 className="dash-section-title">⚠️ {t('dash_danger')}</h2>
          {!deleteConfirm ? (
            <button
              className="btn btn-danger"
              onClick={() => setDeleteConfirm(true)}
            >
              {t('dash_delete_acc')}
            </button>
          ) : (
            <div className="dash-confirm">
              <p>Удалить аккаунт и все данные? Это необратимо.</p>
              <div className="dash-confirm-btns">
                <button className="btn btn-danger" onClick={handleDeleteAccount}>
                  Да, удалить
                </button>
                <button className="btn btn-ghost" onClick={() => setDeleteConfirm(false)}>
                  {t('cancel')}
                </button>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
