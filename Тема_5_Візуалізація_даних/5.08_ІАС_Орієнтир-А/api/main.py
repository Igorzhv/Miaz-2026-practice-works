"""API міні-ІАС «Орієнтир-А»: FastAPI (sync) + psycopg2 (raw SQL).

Запуск з кореня проєкту:  uvicorn api.main:app --reload
"""
from datetime import date, timedelta
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from api.db import fetch_all, fetch_one

app = FastAPI(title="Орієнтир-А API", version="1.0")

# Навчальний проєкт: найпростіший CORS «allow all», щоб web міг звертатися до API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SORTABLE = {"id", "occurred_at", "sector", "direction", "event_type", "intensity"}


# ---------------------------------------------------------------- фільтри
class Filters:
    """Спільні query-параметри для всіх аналітичних ендпоїнтів."""

    def __init__(self, date_from, date_to, sector, direction, event_type, min_intensity):
        self.date_from = date_from
        self.date_to = date_to
        self.sector = sector or None
        self.direction = direction or None
        self.event_type = event_type or None
        self.min_intensity = min_intensity

    def where(self):
        """Повертає (SQL-умову WHERE, список параметрів)."""
        parts, params = [], []
        if self.date_from:
            parts.append("occurred_at >= %s")
            params.append(self.date_from)
        if self.date_to:
            # включно з усім днем 'to'
            parts.append("occurred_at < %s")
            params.append(self.date_to + timedelta(days=1))
        for column in ("sector", "direction", "event_type"):
            value = getattr(self, column)
            if value:
                parts.append(f"{column} = %s")
                params.append(value)
        if self.min_intensity:
            parts.append("intensity >= %s")
            params.append(self.min_intensity)
        clause = ("WHERE " + " AND ".join(parts)) if parts else ""
        return clause, params


def get_filters(
    date_from: Optional[date] = Query(None, alias="from", description="YYYY-MM-DD"),
    date_to: Optional[date] = Query(None, alias="to", description="YYYY-MM-DD"),
    sector: Optional[str] = None,
    direction: Optional[str] = None,
    event_type: Optional[str] = None,
    min_intensity: Optional[int] = Query(None, ge=1, le=50),
) -> Filters:
    """FastAPI сам розбирає й перевіряє дати (422 при неправильному форматі)."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "Дата 'from' пізніша за 'to'")
    return Filters(date_from, date_to, sector, direction, event_type, min_intensity)


# ---------------------------------------------------------------- ендпоїнти
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/filters")
def filters():
    def distinct(col):
        return [r[col] for r in fetch_all(f"SELECT DISTINCT {col} FROM incidents ORDER BY {col}")]

    span = fetch_one("SELECT MIN(occurred_at)::date AS min_date, MAX(occurred_at)::date AS max_date FROM incidents")
    return {
        "sectors": distinct("sector"),
        "directions": distinct("direction"),
        "event_types": distinct("event_type"),
        "min_date": str(span["min_date"]) if span["min_date"] else "",
        "max_date": str(span["max_date"]) if span["max_date"] else "",
    }


@app.get("/kpi")
def kpi(f: Filters = Depends(get_filters)):
    where, params = f.where()
    row = fetch_one(
        f"""SELECT COUNT(*) AS total_incidents,
                   COALESCE(SUM(intensity), 0) AS total_intensity,
                   COALESCE(ROUND(AVG(intensity)::numeric, 1), 0) AS avg_intensity
            FROM incidents {where}""",
        params,
    )
    top = fetch_one(
        f"""SELECT direction FROM incidents {where}
            GROUP BY direction ORDER BY COUNT(*) DESC, direction LIMIT 1""",
        params,
    )
    return {
        "total_incidents": row["total_incidents"],
        "total_intensity": row["total_intensity"],
        "avg_intensity": float(row["avg_intensity"]),
        "top_direction": top["direction"] if top else None,
    }


@app.get("/trend")
def trend(group: str = Query("day", pattern="^(day|week)$"), f: Filters = Depends(get_filters)):
    where, params = f.where()
    rows = fetch_all(
        f"""SELECT date_trunc('{group}', occurred_at)::date AS t, COUNT(*) AS value
            FROM incidents {where}
            GROUP BY 1 ORDER BY 1""",
        params,
    )
    if not rows:
        return []
    # Заповнюємо дні/тижні без подій нулями, щоб на графіку не було «стрибків» через пропуски.
    counts = {r["t"]: r["value"] for r in rows}
    step = timedelta(days=1 if group == "day" else 7)
    result, t = [], rows[0]["t"]
    while t <= rows[-1]["t"]:
        result.append({"t": str(t), "value": counts.get(t, 0)})
        t += step
    return result


def _distribution(column: str, f: Filters):
    where, params = f.where()
    rows = fetch_all(
        f"""SELECT {column} AS label, COUNT(*) AS value
            FROM incidents {where}
            GROUP BY {column} ORDER BY value DESC, label""",
        params,
    )
    return [{"label": r["label"], "value": r["value"]} for r in rows]


@app.get("/distribution/directions")
def distribution_directions(f: Filters = Depends(get_filters)):
    return _distribution("direction", f)


@app.get("/distribution/types")
def distribution_types(f: Filters = Depends(get_filters)):
    return _distribution("event_type", f)


@app.get("/heatmap")
def heatmap(f: Filters = Depends(get_filters)):
    """Матриця «сектор × тиждень»: кількість подій у кожній клітинці."""
    where, params = f.where()
    rows = fetch_all(
        f"""SELECT sector, date_trunc('week', occurred_at)::date AS week, COUNT(*) AS value
            FROM incidents {where}
            GROUP BY sector, week""",
        params,
    )
    weeks = sorted({r["week"] for r in rows})
    sectors = sorted({r["sector"] for r in rows})
    cell = {(r["sector"], r["week"]): r["value"] for r in rows}
    return {
        "columns": [str(w) for w in weeks],
        "rows": [{"sector": s, "values": [cell.get((s, w), 0) for w in weeks]} for s in sectors],
    }


@app.get("/incidents")
def incidents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=5, le=100),
    sort: str = "occurred_at",
    order: str = Query("desc", pattern="^(asc|desc)$"),
    f: Filters = Depends(get_filters),
):
    if sort not in SORTABLE:
        raise HTTPException(400, f"sort має бути одним з: {', '.join(sorted(SORTABLE))}")
    where, params = f.where()
    total = fetch_one(f"SELECT COUNT(*) AS n FROM incidents {where}", params)["n"]
    items = fetch_all(
        f"""SELECT id, occurred_at, sector, direction, event_type, intensity, source
            FROM incidents {where}
            ORDER BY {sort} {order}, id {order}
            LIMIT %s OFFSET %s""",
        params + [page_size, (page - 1) * page_size],
    )
    for item in items:
        item["occurred_at"] = item["occurred_at"].isoformat(sep=" ")
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@app.get("/incidents/{incident_id}")
def incident(incident_id: int):
    row = fetch_one("SELECT * FROM incidents WHERE id = %s", [incident_id])
    if not row:
        raise HTTPException(404, "Запис не знайдено")
    row["occurred_at"] = row["occurred_at"].isoformat(sep=" ")
    return row
