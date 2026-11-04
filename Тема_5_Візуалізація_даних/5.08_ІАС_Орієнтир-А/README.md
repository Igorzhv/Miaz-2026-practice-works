# Практична 5.8. Міні-ІАС «Орієнтир-А»

Тема 5, заняття 8: розробка та демонстрація візуалізацій для різних аудиторій.
Варіант 1 — **«Орієнтир-А»**: зберігання подій у PostgreSQL, фільтрація за періодом,
сектором, напрямком і типом, дашборд «швидкий огляд» з KPI і трендом, режим **executive**
для оперативного розуміння загальної картини.

**Архітектура:** PostgreSQL → FastAPI (sync, psycopg2, raw SQL) → Web (HTML/CSS/JS + Chart.js).
Без Docker, без async, без ORM.

> Усі дані синтетичні (генеруються `db/seed.py`) і призначені лише для навчання.

## Структура

```
5.08_ІАС_Орієнтир-А/
├── api/            FastAPI: main.py (ендпоїнти), db.py (з'єднання з БД)
├── db/             schema.sql (таблиця incidents + індекси), seed.py (500 записів за 90 днів)
├── web/            index.html, app.js, styles.css — дашборд
├── scripts/        init_db / seed_db / smoke_test (.ps1 для Windows, .sh для Linux)
├── docs/           опис API та сценарій демонстрації
├── .env.example    приклад DATABASE_URL
└── requirements.txt
```

## Запуск за 3 хвилини

Потрібні: Python 3.10+ і PostgreSQL (утиліта `psql` має бути в PATH).

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # вкажіть свій USER і PASSWORD у .env
psql -U postgres -c "CREATE DATABASE orientyr_a;"
.\scripts\init_db.ps1
.\scripts\seed_db.ps1
uvicorn api.main:app --reload            # API → http://localhost:8000 (документація: /docs)
# у другому терміналі:
cd web; python -m http.server 5500       # дашборд → http://localhost:5500
.\scripts\smoke_test.ps1                 # перевірка API, має вивести OK
```

### Linux / macOS
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                     # вкажіть свій USER і PASSWORD у .env
psql -U postgres -c "CREATE DATABASE orientyr_a;"
bash scripts/init_db.sh
bash scripts/seed_db.sh
uvicorn api.main:app --reload
# у другому терміналі:
cd web && python -m http.server 5500
bash scripts/smoke_test.sh
```

## Режими для різних аудиторій (`?view=`)

| Режим | Для кого | Що видно |
|---|---|---|
| `executive` (за замовчуванням) | командир / керівник | 4 KPI, тренд, короткий текстовий висновок |
| `analyst` | аналітик | усе: KPI, висновок, тренд, розподіли, heatmap, таблиця з пагінацією і деталями |
| `demo` | відкритий показ | KPI, графіки, heatmap; таблиця прихована, поле `source` не показується ніде |

## Сценарій демонстрації

1. Відкрити `http://localhost:5500/?view=executive` — 4 KPI, тренд і висновок «Головне».
2. Вибрати період за останні 3 тижні і натиснути **Застосувати** — KPI, тренд і висновок оновлюються разом.
3. Перемкнути тренд на **По тижнях**, щоб побачити загальну динаміку без денного шуму.
4. Перейти на `?view=analyst` — з'являються розподіли за напрямками й типами та heatmap «сектор × тиждень».
5. У таблиці відсортувати за інтенсивністю, перейти на наступну сторінку, натиснути **Деталі** — модальне вікно з повним записом.
6. Відфільтрувати один сектор і мінімальну інтенсивність 30 — усі блоки показують лише найсильніші події.
7. Перейти на `?view=demo` — таблиці й джерел немає, лишаються узагальнені показники для відкритого показу.

## Перевірка

`scripts/smoke_test.*` звертається до `/health`, `/filters`, `/kpi`, `/trend` і перевіряє,
що у відповідях є потрібні ключі. Якщо все гаразд, виводиться `OK`.

Опис усіх ендпоїнтів — у [docs/api.md](docs/api.md).
