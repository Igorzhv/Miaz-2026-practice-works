# ІАС «ОБРІЙ» — React + Node.js (Vite) + FastAPI + PostgreSQL

Навчальна інформаційно-аналітична система із синтетичними даними. **Не містить реальної бойової обстановки.**

## Структура

- `frontend/src` — нова React-панель зі статистикою.
- `frontend/legacy` — чинний повний дашборд (карта APP-6, синтетичні удари, документи, редагування). Вбудовується у React через iframe.
- `backend/app` — FastAPI та SQLAlchemy.
- `database` — опис PostgreSQL.
- `docs` — архітектура.
- `tests` — перевірка структури.

## Запуск у VS Code (Windows / PowerShell)

1. Відкрий папку `OBRII_React_FastAPI_PostgreSQL` у VS Code.
2. Скопіюй `.env.example` у `.env` і заповни `PG_PASSWORD` власним паролем PostgreSQL. **Не публікуй `.env`**.
3. У першому терміналі запусти сервер:

```powershell
cd backend
& "C:\Users\Dell\Documents\GitHub\Miaz-2026-practice-works\.venv\Scripts\Activate.ps1"
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

4. У другому терміналі запусти React (потрібен Node.js):

```powershell
cd frontend
npm install
npm run dev
```

5. Відкрий **http://127.0.0.1:5173** (React) або **http://127.0.0.1:8000/legacy** (старий повний дашборд). API: **http://127.0.0.1:8000/docs**.

## Один порт для демонстрації викладачці

Після `npm install` у `frontend` виконай `npm run build`. Тоді FastAPI віддаватиме React на **http://127.0.0.1:8000**; Node.js окремо запускати не потрібно.

## Важливо

- Якщо файл `.env` залишився у старій папці, перенеси його в **корінь нового проєкту**.
- Існуюча база PostgreSQL `obrii` зберігається; не створюй її заново.
- Інтерфейс карти зберігається без зміни поведінки. Перенесення всіх його компонентів у React — окремий наступний етап.
