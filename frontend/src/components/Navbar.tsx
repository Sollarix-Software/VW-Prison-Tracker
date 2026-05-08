import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useLang } from '../context/LanguageContext';
import './Navbar.css';

export default function Navbar() {
  const { pathname } = useLocation();
  const { user } = useAuth();
  const { t } = useLang();

  const navItems = [
    { to: '/', label: t('nav_home'), icon: '⚡' },
    { to: '/bosses', label: t('nav_bosses'), icon: '💀' },
    { to: '/players', label: t('nav_players'), icon: '💬' },
    { to: '/catacombs', label: t('nav_catacombs'), icon: '🏛️' },
    { to: '/factions', label: t('nav_factions'), icon: '🏴' },
  ];

  return (
    <nav className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="navbar-logo">
          <span className="navbar-logo-icon">⛓️</span>
          <div>
            <span className="navbar-logo-text">Prison</span>
            <span className="navbar-logo-sub">VimeWorld</span>
          </div>
        </Link>

        <div className="navbar-links">
          {navItems.map(item => (
            <Link key={item.to} to={item.to}
              className={`navbar-link ${pathname === item.to ? 'active' : ''}`}>
              <span className="navbar-link-icon">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </div>

        <div className="navbar-right">
          <div className="live-dot" />
          <span className="live-text">LIVE</span>
          {user ? (
            <Link
              to="/dashboard"
              className={`btn btn-ghost btn-sm navbar-user-btn ${pathname === '/dashboard' ? 'active' : ''}`}
            >
              <img
                className="navbar-user-avatar"
                src={`https://skin.vimeworld.com/helm/${user.vime_username}.png`}
                alt={user.vime_username}
                onError={e => { (e.target as HTMLImageElement).style.display = 'none'; }}
              />
              {user.vime_username}
              {user.tg_id && <span className="navbar-tg-dot" title="Telegram привязан">✈️</span>}
            </Link>
          ) : (
            <Link to="/login" className="btn btn-primary btn-sm">
              {t('nav_login')}
            </Link>
          )}
        </div>
      </div>
    </nav>
  );
}
