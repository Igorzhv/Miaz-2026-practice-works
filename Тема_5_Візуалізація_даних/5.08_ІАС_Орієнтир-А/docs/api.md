# API «Орієнтир-А»

Базова адреса: `http://localhost:8000`. Інтерактивна документація FastAPI: `/docs`.

## Спільні фільтри

Усі аналітичні ендпоїнти (`/kpi`, `/trend`, `/distribution/*`, `/heatmap`, `/incidents`)
приймають необов'язкові query-параметри:

| Параметр | Формат | Опис |
|---|---|---|
| `from` | `YYYY-MM-DD` | початок періоду (включно) |
| `to` | `YYYY-MM-DD` | кінець періоду (включно) |
| `sector` | текст | точний збіг |
| `direction` | текст | точний збіг |
| `event_type` | текст | точний збіг |
| `min_intensity` | 1..50 | мінімальна інтенсивність |

Неправильна дата повертає `422`, `from > to` повертає `400`.

## Ендпоїнти

| Метод і шлях | Відповідь |
|---|---|
| `GET /health` | `{ "status": "ok" }` |
| `GET /filters` | `{ sectors[], directions[], event_types[], min_date, max_date }` |
| `GET /kpi` | `{ total_incidents, total_intensity, avg_intensity, top_direction }` |
| `GET /trend?group=day\|week` | `[{ t, value }]`, де `value` — кількість подій; періоди без подій мають `value = 0` |
| `GET /distribution/directions` | `[{ label, value }]` |
| `GET /distribution/types` | `[{ label, value }]` |
| `GET /heatmap` | `{ columns: [тижні], rows: [{ sector, values[] }] }`; тиждень позначено датою понеділка |
| `GET /incidents?page=1&page_size=20&sort=occurred_at&order=desc` | `{ total, page, page_size, items[] }`; `page_size` 5..100, `sort` — одне з `id, occurred_at, sector, direction, event_type, intensity` |
| `GET /incidents/{id}` | повний запис або `404` |

## Безпека SQL

Значення фільтрів передаються в psycopg2 як параметри (`%s`), а не вставляються в текст запиту.
Назви колонок для сортування й групування беруться лише з фіксованого білого списку.
