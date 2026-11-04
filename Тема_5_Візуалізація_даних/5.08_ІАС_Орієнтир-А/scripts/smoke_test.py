"""Мінімальна перевірка працездатності API (лише стандартна бібліотека).

Запуск: python scripts/smoke_test.py [http://localhost:8000]
"""
import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"

CHECKS = [
    ("/health", lambda d: d.get("status") == "ok"),
    ("/filters", lambda d: {"sectors", "directions", "event_types", "min_date", "max_date"} <= d.keys()),
    ("/kpi", lambda d: {"total_incidents", "total_intensity", "avg_intensity", "top_direction"} <= d.keys()),
    ("/trend", lambda d: isinstance(d, list) and (not d or {"t", "value"} <= d[0].keys())),
]

failed = 0
for path, ok in CHECKS:
    try:
        with urllib.request.urlopen(BASE + path, timeout=10) as resp:
            data = json.load(resp)
        good = ok(data)
    except Exception as exc:  # noqa: BLE001
        good, data = False, exc
    print(f"{'OK  ' if good else 'FAIL'} {path}" + ("" if good else f"  -> {data}"))
    failed += not good

print("OK" if not failed else f"FAILED: {failed}")
sys.exit(1 if failed else 0)
