"""Завантаження, очищення, розбиття і підготовка ознак.

Усі параметри, що «вчаться» на даних (медіани для заповнення, межі класів, масштабування),
обчислюються лише на train — так контролюється витік даних (leakage).
"""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
LOG_COLUMNS = ["sqft_living", "sqft_lot", "sqft_above", "sqft_basement", "sqft_living15", "sqft_lot15"]


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def load_raw(cfg=None):
    cfg = cfg or load_config()
    return pd.read_csv(ROOT / cfg["data_path"], parse_dates=["date"])


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Очищення без статистик з даних (їх рахуємо пізніше лише на train)."""
    df = df.copy()
    # 177 будинків продано двічі: лишаємо останній продаж, щоб той самий будинок
    # не потрапив одночасно в train і test
    df = df.sort_values("date").drop_duplicates("id", keep="last")
    # нереальні значення → пропуск (0 спалень/ванних, 33 спальні на 1620 кв. футів)
    df["bedrooms"] = df["bedrooms"].replace(0, np.nan)
    df.loc[df["bedrooms"] > 15, "bedrooms"] = np.nan
    df["bathrooms"] = df["bathrooms"].replace(0, np.nan)
    # yr_renovated = 0 означає «ремонту не було», а не пропуск
    df["renovated"] = (df["yr_renovated"] > 0).astype(int)
    return df.reset_index(drop=True)


def split(df: pd.DataFrame, cfg=None):
    """Стратифіковане розбиття train/val/test за децилями ціни (лише для балансу частин)."""
    cfg = cfg or load_config()
    s = cfg["split"]
    strata = pd.qcut(df["price"], 10, labels=False)
    train, rest = train_test_split(df, train_size=s["train"], stratify=strata, random_state=s["seed"])
    rel_val = s["val"] / (s["val"] + s["test"])
    val, test = train_test_split(rest, train_size=rel_val, stratify=strata.loc[rest.index], random_state=s["seed"])
    return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)


@dataclass
class Prepared:
    X_train: np.ndarray
    y_train: np.ndarray
    X_val: np.ndarray
    y_val: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    thresholds: tuple
    feature_names: list
    frames: dict  # сирі train/val/test (для аналізу помилок)


def make_target(price: pd.Series, thresholds) -> np.ndarray:
    t1, t2 = thresholds
    return np.where(price < t1, 0, np.where(price < t2, 1, 2))


def prepare(cfg=None, log_features=False, scale=True) -> Prepared:
    cfg = cfg or load_config()
    df = clean(load_raw(cfg))
    train, val, test = split(df, cfg)

    # Межі класів — терцилі ціни лише на train
    thresholds = tuple(train["price"].quantile([1 / 3, 2 / 3]).round(-3))

    feats = cfg["features"]
    medians = train[feats].median()  # заповнення пропусків — медіанами train

    def features(frame):
        X = frame[feats].fillna(medians).astype(float)
        if log_features:
            X[LOG_COLUMNS] = np.log1p(X[LOG_COLUMNS])
        return X

    Xtr, Xva, Xte = features(train), features(val), features(test)
    if scale:
        scaler = StandardScaler().fit(Xtr)
        Xtr, Xva, Xte = (scaler.transform(x) for x in (Xtr, Xva, Xte))
    else:
        Xtr, Xva, Xte = Xtr.values, Xva.values, Xte.values

    return Prepared(
        X_train=np.asarray(Xtr, dtype=np.float32), y_train=make_target(train["price"], thresholds),
        X_val=np.asarray(Xva, dtype=np.float32), y_val=make_target(val["price"], thresholds),
        X_test=np.asarray(Xte, dtype=np.float32), y_test=make_target(test["price"], thresholds),
        thresholds=thresholds, feature_names=feats,
        frames={"train": train, "val": val, "test": test},
    )
