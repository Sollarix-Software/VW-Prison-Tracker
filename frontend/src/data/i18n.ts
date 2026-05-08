/**
 * Переводы интерфейса.
 * Добавляй новые ключи сюда — компоненты подхватят автоматически.
 */

export type Lang = 'ru' | 'en' | 'ua';

type Translations = typeof ru;

const ru = {
  // Навигация
  nav_home:       'Главная',
  nav_bosses:     'Боссы',
  nav_players:    'Игроки',
  nav_catacombs:  'Катакомбы',
  nav_factions:   'Фракции',
  nav_login:      'Войти',
  nav_dashboard:  'Кабинет',
  nav_logout:     'Выйти',

  // Home
  home_title:     'VimeWorld Prison Tracker',
  home_subtitle:  'Отслеживай боссов, рекорды и активность в реальном времени',
  home_bosses:    'Таймеры боссов',
  home_catacombs: 'Рекорды катакомб',
  home_players:   'Активные игроки',
  home_open:      'Открыть',

  // Bosses
  bosses_title:   'Таймеры боссов',
  boss_alive:     'Живой',
  boss_dead:      'Мёртв',
  boss_soon:      'Скоро',
  boss_unknown:   'Неизвестно',
  boss_respawn:   'Респавн через',
  boss_killed:    'Убит',

  // Players
  players_title:  'Активные игроки',
  players_msgs:   'сообщений',
  players_last:   'Последний раз',

  // Catacombs
  cata_title:     'Рекорды катакомб',
  cata_time:      'Время',
  cata_player:    'Игрок',
  cata_type:      'Тип',

  // Factions
  factions_title: 'Фракции',

  // Dashboard
  dash_title:     'Личный кабинет',
  dash_profile:   'Профиль VimeWorld',
  dash_telegram:  'Telegram',
  dash_tg_linked: '✅ Привязан',
  dash_tg_link:   '🔗 Привязать Telegram',
  dash_notify:    'Личные уведомления',
  dash_groups:    'Групповые чаты',
  dash_danger:    'Опасная зона',
  dash_delete_acc:'🗑️ Удалить аккаунт',
  dash_loading:   'Загрузка...',

  // Login
  login_title:    'Войти в Sollarix',
  login_subtitle: 'Введи токен VimeWorld для входа',
  login_btn:      'Войти',
  login_hint:     'Получи токен командой /api auth в игре',

  // Footer
  footer_lang:    'Язык интерфейса',
  footer_theme:   'Тема оформления',
  footer_changelog: 'История изменений',
  footer_contacts: 'Контакты',
  footer_email_label: 'Электронная почта',
  footer_email_note: 'Пишите по вопросам сотрудничества, ошибкам и предложениям. Обычно отвечаем в течение 24 часов.',

  // Common
  save:           'Сохранить',
  cancel:         'Отмена',
  loading:        'Загрузка...',
  error:          'Ошибка',
  refresh:        '🔄 Обновить',
  always:         'Всегда',
  offline:        'Оффлайн',
  online:         'Онлайн',

  // Home Stats
  stat_alive_bosses: 'Живых боссов',
  stat_soon_bosses: 'Скоро появятся',
  stat_soon_sub: 'менее 10 минут',
  stat_active_chats: 'Активных в чате',
  stat_leader: 'лидер:',
  stat_best_record: 'Лучший рекорд',

  // Cookie
  cookie_text: 'Мы используем файлы cookie и Яндекс.Метрику для анализа трафика и улучшения работы сайта.',
  cookie_accept: 'Понятно',
};

const en: Translations = {
  nav_home:       'Home',
  nav_bosses:     'Bosses',
  nav_players:    'Players',
  nav_catacombs:  'Catacombs',
  nav_factions:   'Factions',
  nav_login:      'Login',
  nav_dashboard:  'Dashboard',
  nav_logout:     'Logout',

  home_title:     'VimeWorld Prison Tracker',
  home_subtitle:  'Track bosses, records and activity in real time',
  home_bosses:    'Boss Timers',
  home_catacombs: 'Catacomb Records',
  home_players:   'Active Players',
  home_open:      'Open',

  bosses_title:   'Boss Timers',
  boss_alive:     'Alive',
  boss_dead:      'Dead',
  boss_soon:      'Soon',
  boss_unknown:   'Unknown',
  boss_respawn:   'Respawn in',
  boss_killed:    'Killed',

  players_title:  'Active Players',
  players_msgs:   'messages',
  players_last:   'Last seen',

  cata_title:     'Catacomb Records',
  cata_time:      'Time',
  cata_player:    'Player',
  cata_type:      'Type',

  factions_title: 'Factions',

  dash_title:     'Dashboard',
  dash_profile:   'VimeWorld Profile',
  dash_telegram:  'Telegram',
  dash_tg_linked: '✅ Linked',
  dash_tg_link:   '🔗 Link Telegram',
  dash_notify:    'Personal Notifications',
  dash_groups:    'Group Chats',
  dash_danger:    'Danger Zone',
  dash_delete_acc:'🗑️ Delete Account',
  dash_loading:   'Loading...',

  login_title:    'Sign in to Sollarix',
  login_subtitle: 'Enter your VimeWorld token to log in',
  login_btn:      'Sign In',
  login_hint:     'Get your token with /api auth in-game',

  footer_lang:    'Interface Language',
  footer_theme:   'Theme',
  footer_changelog: 'Changelog',
  footer_contacts: 'Contacts',
  footer_email_label: 'Email',
  footer_email_note: 'Write us about bugs, suggestions or collaboration. We usually reply within 24 hours.',

  save:           'Save',
  cancel:         'Cancel',
  loading:        'Loading...',
  error:          'Error',
  refresh:        '🔄 Refresh',
  always:         'Always',
  offline:        'Offline',
  online:         'Online',

  stat_alive_bosses: 'Alive Bosses',
  stat_soon_bosses: 'Spawning Soon',
  stat_soon_sub: 'under 10 mins',
  stat_active_chats: 'Active in Chat',
  stat_leader: 'leader:',
  stat_best_record: 'Best Record',

  cookie_text: 'We use cookies and Yandex.Metrica to analyze traffic and improve the website.',
  cookie_accept: 'Got it',
};

const ua: Translations = {
  nav_home:       'Головна',
  nav_bosses:     'Боси',
  nav_players:    'Гравці',
  nav_catacombs:  'Катакомби',
  nav_factions:   'Фракції',
  nav_login:      'Увійти',
  nav_dashboard:  'Кабінет',
  nav_logout:     'Вийти',

  home_title:     'VimeWorld Prison Tracker',
  home_subtitle:  'Відстежуй босів, рекорди та активність у реальному часі',
  home_bosses:    'Таймери босів',
  home_catacombs: 'Рекорди катакомб',
  home_players:   'Активні гравці',
  home_open:      'Відкрити',

  bosses_title:   'Таймери босів',
  boss_alive:     'Живий',
  boss_dead:      'Мертвий',
  boss_soon:      'Скоро',
  boss_unknown:   'Невідомо',
  boss_respawn:   'Респавн через',
  boss_killed:    'Вбито',

  players_title:  'Активні гравці',
  players_msgs:   'повідомлень',
  players_last:   'Востаннє',

  cata_title:     'Рекорди катакомб',
  cata_time:      'Час',
  cata_player:    'Гравець',
  cata_type:      'Тип',

  factions_title: 'Фракції',

  dash_title:     'Особистий кабінет',
  dash_profile:   'Профіль VimeWorld',
  dash_telegram:  'Telegram',
  dash_tg_linked: '✅ Прив\'язано',
  dash_tg_link:   '🔗 Прив\'язати Telegram',
  dash_notify:    'Особисті сповіщення',
  dash_groups:    'Групові чати',
  dash_danger:    'Небезпечна зона',
  dash_delete_acc:'🗑️ Видалити акаунт',
  dash_loading:   'Завантаження...',

  login_title:    'Увійти до Sollarix',
  login_subtitle: 'Введи токен VimeWorld для входу',
  login_btn:      'Увійти',
  login_hint:     'Отримай токен командою /api auth у грі',

  footer_lang:    'Мова інтерфейсу',
  footer_theme:   'Тема оформлення',
  footer_changelog: 'Історія змін',
  footer_contacts: 'Контакти',
  footer_email_label: 'Електронна пошта',
  footer_email_note: 'Пишіть з питань співпраці, помилок та пропозицій. Зазвичай відповідаємо протягом 24 годин.',

  save:           'Зберегти',
  cancel:         'Скасувати',
  loading:        'Завантаження...',
  error:          'Помилка',
  refresh:        '🔄 Оновити',
  always:         'Завжди',
  offline:        'Офлайн',
  online:         'Онлайн',

  stat_alive_bosses: 'Живих босів',
  stat_soon_bosses: 'Скоро з\'являться',
  stat_soon_sub: 'менше 10 хвилин',
  stat_active_chats: 'Активних в чаті',
  stat_leader: 'лідер:',
  stat_best_record: 'Найкращий рекорд',

  cookie_text: 'Ми використовуємо файли cookie та Яндекс.Метрику для аналізу трафіку та покращення роботи сайту.',
  cookie_accept: 'Зрозуміло',
};

export const translations: Record<Lang, Translations> = { ru, en, ua };
export type TranslationKey = keyof Translations;
