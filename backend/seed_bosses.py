"""
Заполнение таблицы bosses данными из анализа реальных логов.
17 боссов Prison (без Prison Lite).

Запуск из папки backend/:
    python seed_bosses.py
"""
import asyncio
from sqlalchemy import text
from app.database import AsyncSessionLocal

# (display_name, log_name, cooldown_minutes)
# КД пересчитан по временным меткам логов с фильтрацией:
#   - удалены интервалы < 15 мин (серверные рестарты)
#   - удалены выбросы по IQR
#   - округлено до кратного 5 мин ближайшего к median/avg
#
# Статистика: kills / min / p25 / median / avg_clean
BOSSES = [
    # ──── Быстрые (~20–35 мин) ────────────────────────────────────────────
    # kills=61  min=16m  p25=23m  median=28m  avg=32m
    # Проверено вживую: сервер даёт 18 мин, сайт 24 → реальный КД = 24 мин
    # (логи дают +4-6 мин сверху = время пока игроки добегут и убьют)
    ("Королевский зомби",         "Королевский зомби",         24),
    # kills=50  min=17m  p25=44m  median=52m  avg=49m  → 50 мин
    ("Холуй",                     "Холуй",                     50),
    # ──── Средние (~60–90 мин) ────────────────────────────────────────────
    # kills=46  min=17m  p25=54m  median=60m  avg=59m  → 60 мин
    ("Чертенок",                  "Чертенок",                  60),
    # kills=43  min=18m  p25=61m  median=67m  avg=64m  → 65 мин
    ("Рыло",                      "Рыло",                      65),
    # kills=36  min=18m  p25=64m  median=72m  avg=66m  → 70 мин
    ("Сточный слизень",           "Сточный слизень",           70),
    # kills=29  min=18m  p25=72m  median=85m  avg=76m  → 80 мин
    ("Фенрир",                    "Фенрир",                    80),
    # kills=28  min=22m  p25=91m  median=98m  avg=90m  → 90 мин
    ("Всадники апокалипсиса",     "Всадники апокалипсиса",     90),
    # kills=24  min=20m  p25=106m median=125m avg=116m → 120 мин
    ("Матка",                     "Матка",                     120),
    # ──── Долгие (~2–3 часа) ──────────────────────────────────────────────
    # kills=19  min=21m  p25=144m median=168m avg=137m → 150 мин
    ("Коровка из Коровёнки",      "Коровка из Коровёнки",      150),
    # kills=19  min=19m  p25=148m median=156m avg=138m → 150 мин
    ("Левиафан",                  "Левиафан",                  150),
    # kills=17  min=17m  p25=106m median=185m avg=142m → 150 мин
    ("Лепрекон Игор",             "Лепрекон Игор",             150),
    # kills=15  min=18m  p25=106m median=182m avg=139m → 150 мин
    ("Йети",                      "Йети",                      150),
    # kills=14  min=16m  p25=105m median=168m avg=139m → 150 мин
    ("Кислотный слизень",         "Кислотный слизень",         150),
    # kills=12  min=22m  p25=105m median=259m avg=177m → 180 мин (мало данных, выбросы)
    ("Кролик Багз",               "Кролик Багз",               180),
    # kills=10  min=26m  p25=104m median=160m avg=96m  → 120 мин (мало данных)
    ("Небесный владыка",          "Небесный владыка",           120),
    # kills=8   min=15m  p25=21m  median=104m avg=133m → мало данных → 120 мин
    ("Житель края",               "Житель края",               120),
    # Редкий — мало убийств в логах → оставляем 180 мин
    ("Хранитель подводного мира", "Хранитель подводного мира", 180),
]


async def main() -> None:
    async with AsyncSessionLocal() as session:
        for name, log_name, cd_min in BOSSES:
            cd_sec = cd_min * 60
            await session.execute(
                text("""
                    INSERT INTO bosses (name, log_name, cooldown_seconds)
                    VALUES (:name, :log_name, :cd)
                    ON CONFLICT (name) DO UPDATE
                        SET log_name         = EXCLUDED.log_name,
                            cooldown_seconds = EXCLUDED.cooldown_seconds
                """),
                {"name": name, "log_name": log_name, "cd": cd_sec},
            )
        await session.commit()

    print(f"✅ Добавлено/обновлено {len(BOSSES)} боссов:")
    for name, _, cd_min in BOSSES:
        h, m = divmod(cd_min, 60)
        label = f"{h}ч {m}м" if h else f"{m}м"
        print(f"   {name:<35} КД: {label}")


if __name__ == "__main__":
    asyncio.run(main())
