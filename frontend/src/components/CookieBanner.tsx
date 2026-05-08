import { useState, useEffect } from 'react';
import { useLang } from '../context/LanguageContext';
import './CookieBanner.css';

export default function CookieBanner() {
  const { t } = useLang();
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const accepted = localStorage.getItem('sollarix_cookie_accepted');
    if (!accepted) {
      setIsVisible(true);
    }
  }, []);

  if (!isVisible) return null;

  const handleAccept = () => {
    localStorage.setItem('sollarix_cookie_accepted', 'true');
    setIsVisible(false);
  };

  return (
    <div className="cookie-banner animate-fade-in-up">
      <div className="cookie-banner-content">
        <span className="cookie-banner-icon">🍪</span>
        <p className="cookie-banner-text">
          {t('cookie_text')}
        </p>
        <button className="btn btn-primary btn-sm" onClick={handleAccept}>
          {t('cookie_accept')}
        </button>
      </div>
    </div>
  );
}
