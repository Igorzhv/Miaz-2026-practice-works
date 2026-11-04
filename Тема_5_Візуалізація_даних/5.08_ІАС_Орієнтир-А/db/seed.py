"""Наповнення таблиці incidents навчальними (синтетичними) даними.

Генерує 500 записів за останні 90 днів:
5 секторів, 6 напрямків, 5 типів подій, інтенсивність 1..50.
Дані вигадані й призначені лише для навчання.

Запуск з кореня проєкту:  python db/seed.py
"""
import os
import random
from datetime import datetime, timedelta

import psycopg2
from dotenv import load_dotenv

load_dotenv()

N_RECORDS = 500
DAYS_BACK = 90
SEED = 42

SECTORS = ["Сектор А", "Сектор Б", "Сектор В", "Сектор Г", "Сектор Д"]
DIRECTIONS = ["Північний", "Північно-східний", "Східний",
              "Південно-східний", "Південний", "Центральний"]
EVENT_TYPES = ["Обстріл", "Активність БпЛА", "Рух техніки",
               "Інженерні роботи", "Радіоелектронна активність"]
SOURCES = ["Спостережний пункт", "Аеророзвідка", "Радіорозвідка",
           "Донесення підрозділу", "Відкриті джерела"]

# Різна «вага» напрямків і секторів, щоб у даних був помітний розподіл,
# а не рівномірний шум.
DIRECTION_WEIGHTS = [3, 5, 8, 4, 2, 1]
SECTOR_WEIGHTS = [5, 3, 4, 2, 1]
TYPE_BASE_INTENSITY = {
    "Обстріл": 30,
    "Активність БпЛА": 22,
    "Рух техніки": 18,
    "Інженерні роботи": 10,
    "Радіоелектронна активність": 14,
}


def make_record(rng: random.Random, now: datetime):
    days_ago = rng.random() * DAYS_BACK
    # Невелике зростання активності в останні 3 тижні — щоб тренд був видимим.
    if rng.random() < 0.25:
        days_ago = rng.random() * 21
    occurred_at = (now - timedelta(days=days_ago)).replace(microsecond=0)

    sector = rng.choices(SECTORS, weights=SECTOR_WEIGHTS)[0]
    direction = rng.choices(DIRECTIONS, weights=DIRECTION_WEIGHTS)[0]
    event_type = rng.choice(EVENT_TYPES)
    base = TYPE_BASE_INTENSITY[event_type]
    intensity = max(1, min(50, int(rng.gauss(base, 8))))
    source = rng.choice(SOURCES)
    summary = (f"{event_type}: {direction.lower()} напрямок, {sector.lower()}. "
               f"Оцінка інтенсивності {intensity}/50 (навчальний запис).")
    return occurred_at, sector, direction, event_type, intensity, source, summary


def main():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL не задано. Скопіюйте .env.example у .env і вкажіть параметри БД.")

    rng = random.Random(SEED)
    now = datetime.now()
    rows = [make_record(rng, now) for _ in range(N_RECORDS)]

    conn = psycopg2.connect(url)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("TRUNCATE incidents RESTART IDENTITY")
            cur.executemany(
                """INSERT INTO incidents
                   (occurred_at, sector, direction, event_type, intensity, source, summary)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                rows,
            )
        print(f"OK: додано {len(rows)} записів у incidents")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
