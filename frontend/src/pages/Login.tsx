import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useLang } from '../context/LanguageContext';
import './Login.css';

export default function Login() {
  const { user, login, logout } = useAuth();
  const { t } = useLang();
  const [token, setToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token.trim()) return;
    setLoading(true);
    setError('');
    try {
      await login(token.trim());
      navigate('/');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Неизвестная ошибка';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  // Если уже залогинен — показываем профиль
  if (user) {
    return (
      <div className="login-page">
        <div className="login-card glass">
          <div className="login-logo">
            <span className="login-logo-icon animate-float">⛓️</span>
            <h1 className="login-title">Добро пожаловать!</h1>
            <p className="login-subtitle">{user.vime_username}</p>
          </div>
          <div className="login-info" style={{ background: 'var(--accent-green-dim)', borderColor: 'rgba(16,185,129,0.25)' }}>
            <div className="login-info-icon">✅</div>
            <div className="login-info-text">Ты авторизован через VimeWorld</div>
          </div>
          <button className="btn btn-ghost login-btn" onClick={logout}>
            🚪 {t('nav_logout')}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="login-page">
      <div className="login-card glass">
        <div className="login-logo">
          <span className="login-logo-icon animate-float">⛓️</span>
          <h1 className="login-title">{t('login_title')}</h1>
          <p className="login-subtitle">{t('login_subtitle')}</p>
        </div>

        <div className="login-info">
          <div className="login-info-icon">ℹ️</div>
          <div className="login-info-text">
            {t('login_hint')}
          </div>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <label className="login-label">API Auth Token</label>
          <input
            type="text"
            className="login-input"
            placeholder="Вставь токен из /api auth"
            value={token}
            onChange={e => setToken(e.target.value)}
            autoComplete="off"
            spellCheck={false}
          />

          {error && <div className="login-error">{error}</div>}

          <button type="submit"
            className={`btn btn-primary login-btn ${loading ? 'loading' : ''}`}
            disabled={loading || !token.trim()}>
            {loading
              ? <><span className="login-spinner" />{t('loading')}</>
              : <>🔑 {t('login_btn')}</>}
          </button>
        </form>

        <div className="login-footer">
          Авторизация нужна только для настройки уведомлений.
          Все данные на сайте доступны без входа.
        </div>
      </div>
    </div>
  );
}
