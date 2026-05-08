import { useState, useEffect, useRef } from 'react';
import './Footer.css';
import { CHANGELOG } from '../data/changelog';
import { useLang } from '../context/LanguageContext';
import type { Lang } from '../data/i18n';

/* ─── Types ─── */
type PanelType = 'lang' | 'theme' | 'changelog' | 'contacts' | null;

const LANGUAGES: { code: Lang; label: string; flag: string }[] = [
  { code: 'ru', label: 'Русский',    flag: '🇷🇺' },
  { code: 'en', label: 'English',    flag: '🇬🇧' },
  { code: 'ua', label: 'Українська', flag: '🇺🇦' },
];

const THEMES = [
  { id: 'dark',   label: 'Тёмная',   icon: '🌑', desc: 'По умолчанию' },
  { id: 'abyss',  label: 'Бездна',   icon: '🔵', desc: 'Синий акцент' },
  { id: 'ember',  label: 'Ember',    icon: '🔴', desc: 'Красный акцент' },
  { id: 'forest', label: 'Лес',      icon: '🟢', desc: 'Зелёный акцент' },
];


function applyTheme(themeId: string) {
  const root = document.documentElement;
  const map: Record<string, Record<string, string>> = {
    dark:   { '--accent-purple': '#8b5cf6', '--accent-cyan': '#06b6d4', '--bg-base': '#080b12', '--bg-surface': '#0e1420' },
    abyss:  { '--accent-purple': '#3b82f6', '--accent-cyan': '#0ea5e9', '--bg-base': '#050a14', '--bg-surface': '#0a1220' },
    ember:  { '--accent-purple': '#ef4444', '--accent-cyan': '#f97316', '--bg-base': '#120808', '--bg-surface': '#1a0d0d' },
    forest: { '--accent-purple': '#10b981', '--accent-cyan': '#34d399', '--bg-base': '#080f0a', '--bg-surface': '#0e1810' },
  };
  const vars = map[themeId] || map['dark'];
  Object.entries(vars).forEach(([k, v]) => root.style.setProperty(k, v));
  localStorage.setItem('sollarix_theme', themeId);
}

export default function Footer() {
  const { lang, setLang, t } = useLang();
  const [open, setOpen] = useState<PanelType>(null);
  const [theme, setTheme] = useState(() => localStorage.getItem('sollarix_theme') || 'dark');
  const panelRef = useRef<HTMLDivElement>(null);

  // Init theme on mount
  useEffect(() => { applyTheme(theme); }, []);

  // Click outside to close
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) {
        setOpen(null);
      }
    };
    if (open) document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, [open]);

  function togglePanel(p: PanelType) {
    setOpen(prev => prev === p ? null : p);
  }

  function selectLang(code: Lang) {
    setLang(code);
    setOpen(null);
  }

  function selectTheme(id: string) {
    setTheme(id);
    applyTheme(id);
  }

  const tagClass = (tag: string) =>
    tag === 'NEW' ? 'cl-tag cl-tag-new' :
    tag === 'UPD' ? 'cl-tag cl-tag-upd' : 'cl-tag cl-tag-init';

  return (
    <footer className="site-footer">
      {/* Панель-попап */}
      {open && (
        <div className="footer-panel-wrap" ref={panelRef}>
          <div className="footer-panel glass animate-fade-in">

            {/* ── Язык ── */}
            {open === 'lang' && (
              <>
                <div className="fp-header">🌐 {t('footer_lang')}</div>
                <div className="fp-body">
                  {LANGUAGES.map(l => (
                    <button
                      key={l.code}
                      className={`fp-option${lang === l.code ? ' active' : ''}`}
                      onClick={() => selectLang(l.code)}
                    >
                      <span className="fp-option-icon">{l.flag}</span>
                      <span className="fp-option-label">{l.label}</span>
                      {lang === l.code && <span className="fp-check">✓</span>}
                    </button>
                  ))}
                </div>
              </>
            )}

            {/* ── Тема ── */}
            {open === 'theme' && (
              <>
                <div className="fp-header">🎨 {t('footer_theme')}</div>
                <div className="fp-body">
                  {THEMES.map(t => (
                    <button
                      key={t.id}
                      className={`fp-option${theme === t.id ? ' active' : ''}`}
                      onClick={() => selectTheme(t.id)}
                    >
                      <span className="fp-option-icon">{t.icon}</span>
                      <div className="fp-option-info">
                        <span className="fp-option-label">{t.label}</span>
                        <span className="fp-option-desc">{t.desc}</span>
                      </div>
                      {theme === t.id && <span className="fp-check">✓</span>}
                    </button>
                  ))}
                </div>
              </>
            )}

            {/* ── Changelog ── */}
            {open === 'changelog' && (
              <>
                <div className="fp-header">📋 {t('footer_changelog')}</div>
                <div className="fp-body fp-scroll">
                  {CHANGELOG.map(entry => (
                    <div key={entry.version} className="cl-entry">
                      <div className="cl-meta">
                        <span className="cl-version">v{entry.version}</span>
                        <span className={tagClass(entry.tag)}>{entry.tag}</span>
                        <span className="cl-date">{entry.date}</span>
                      </div>
                      <ul className="cl-items">
                        {entry.items.map((item, i) => (
                          <li key={i}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </>
            )}

            {/* ── Контакты ── */}
            {open === 'contacts' && (
              <>
                <div className="fp-header">✉️ {t('footer_contacts')}</div>
                <div className="fp-body">
                  <div className="contact-row">
                    <span className="contact-icon">📧</span>
                    <div>
                      <div className="contact-label">{t('footer_email_label')}</div>
                      <a href="mailto:admin@sollarix.su" className="contact-value">
                        admin@sollarix.su
                      </a>
                    </div>
                  </div>
                  <p className="contact-note">{t('footer_email_note')}</p>
                </div>
              </>
            )}

          </div>
        </div>
      )}

      {/* ── Bottom bar ── */}
      <div className="footer-bar">
        {/* Кнопки слева */}
        <div className="footer-btns">
          <button
            className={`footer-btn${open === 'lang' ? ' active' : ''}`}
            onClick={() => togglePanel('lang')}
            title="Язык"
          >
            🌐 <span>{LANGUAGES.find(l => l.code === lang)?.flag}</span>
          </button>
          <button
            className={`footer-btn${open === 'theme' ? ' active' : ''}`}
            onClick={() => togglePanel('theme')}
            title="Тема"
          >
            🎨
          </button>
          <button
            className={`footer-btn${open === 'changelog' ? ' active' : ''}`}
            onClick={() => togglePanel('changelog')}
            title="Changelog"
          >
            📋
          </button>
          <button
            className={`footer-btn${open === 'contacts' ? ' active' : ''}`}
            onClick={() => togglePanel('contacts')}
            title="Контакты"
          >
            ✉️
          </button>
        </div>

        {/* Copyright справа */}
        <span className="footer-copy">
          © {new Date().getFullYear()} Sollarix LLC
        </span>
      </div>
    </footer>
  );
}
