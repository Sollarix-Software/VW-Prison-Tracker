/**
 * История изменений Sollarix.
 * Редактируй только этот файл — Footer подхватит автоматически.
 */

export interface ChangelogEntry {
  version: string;
  date: string;
  tag: 'NEW' | 'UPD' | 'FIX' | 'INIT';
  items: string[];
}

export const CHANGELOG: ChangelogEntry[] = [
  {
    version: '0.3.0',
    date: '2026-05-08',
    tag: 'NEW',
    items: [
      'Личный кабинет (Dashboard) с настройками профиля',
      'Telegram уведомления — личные и в группы',
      'Групповые чаты: простой и детальный режим',
      'Настройка notify_when: всегда / онлайн / оффлайн',
      'Привязка Telegram ID через Dashboard',
    ],
  },
  {
    version: '0.2.0',
    date: '2026-05-07',
    tag: 'UPD',
    items: [
      'Авторизация через VimeWorld Token',
      'Страница фракций — баланс и статистика',
      'Скины через skin.vimeworld.com',
      'Исправлены таймзоны и таймеры боссов',
      'WebSocket реалтайм обновления',
    ],
  },
  {
    version: '0.1.0',
    date: '2026-05-06',
    tag: 'INIT',
    items: [
      'Запуск проекта Sollarix',
      'Трекер боссов с КД таймерами',
      'Рейтинг катакомб',
      'Активность игроков чата',
      'Log Agent для парсинга логов',
    ],
  },
];
