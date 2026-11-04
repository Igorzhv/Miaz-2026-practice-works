"""Метрики і запис результатів експериментів."""
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parents[1]
METRICS_CSV = ROOT / "results" / "metrics.csv"


def scores(y_true, y_pred) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_f1": f1_score(y_true, y_pred, average="macro"),
    }


def save_rows(rows: list, replace_runs: list):
    """Додає рядки в results/metrics.csv, замінюючи попередні записи тих самих run."""
    new = pd.DataFrame(rows)
    if METRICS_CSV.exists():
        old = pd.read_csv(METRICS_CSV)
        old = old[~old["run"].isin(replace_runs)]
        new = pd.concat([old, new], ignore_index=True)
    METRICS_CSV.parent.mkdir(exist_ok=True)
    new.to_csv(METRICS_CSV, index=False, float_format="%.4f")
    return new
