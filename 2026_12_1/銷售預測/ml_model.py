"""廣告投放與銷售額預測的機器學習與資料分析模組。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

DEFAULT_CSV_PATH = Path(__file__).resolve().parent / "advSale.csv"

FEATURE_COLUMNS: list[str] = ["電視廣告", "廣播廣告", "社群媒體廣告"]
TARGET_COLUMN: str = "銷售額"
INFLUENCER_COLUMN: str = "網紅廣告"
INFLUENCER_ORDER: list[str] = ["小於一萬", "一萬到十萬", "十萬到百萬", "大於百萬"]


@dataclass(frozen=True)
class ModelResult:
    """封裝訓練完成的線性迴歸模型與評估指標。"""

    model: LinearRegression
    r2_full: float
    r2_test: float
    rmse_test: float
    mae_test: float
    intercept: float
    coefficients: dict[str, float]


def load_sales_data(csv_path: Path = DEFAULT_CSV_PATH) -> pd.DataFrame:
    """讀取廣告銷售資料 CSV 並驗證必要欄位。"""
    df = pd.read_csv(csv_path)
    required_columns = set(FEATURE_COLUMNS + [INFLUENCER_COLUMN, TARGET_COLUMN])
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"資料檔缺少必要欄位：{sorted(missing)}")
    return df


def compute_overview_stats(df: pd.DataFrame) -> dict[str, Any]:
    """計算總覽頁面所需的 KPI、相關性與網紅級距統計。"""
    total_rows = int(len(df))
    missing_count = int(df.isna().sum().sum())

    def _summary(col: str) -> dict[str, float]:
        values = df[col].to_numpy(dtype=float)
        return {
            "mean": float(np.mean(values)),
            "min": float(np.min(values)),
            "max": float(np.max(values)),
        }

    kpis = {
        TARGET_COLUMN: _summary(TARGET_COLUMN),
        "電視廣告": _summary("電視廣告"),
        "廣播廣告": _summary("廣播廣告"),
        "社群媒體廣告": _summary("社群媒體廣告"),
    }

    target_values = df[TARGET_COLUMN].to_numpy(dtype=float)
    correlations = pd.DataFrame(
        {
            "通路": FEATURE_COLUMNS,
            "相關係數": [
                float(np.corrcoef(df[col].to_numpy(dtype=float), target_values)[0, 1])
                for col in FEATURE_COLUMNS
            ],
        }
    )

    influencer_stats = (
        df.groupby(INFLUENCER_COLUMN, observed=False)[TARGET_COLUMN]
        .agg(樣本數="count", 平均銷售額="mean")
        .reindex(INFLUENCER_ORDER)
        .reset_index()
    )
    influencer_stats["樣本數"] = influencer_stats["樣本數"].astype(int)
    influencer_stats["平均銷售額"] = influencer_stats["平均銷售額"].astype(float)

    return {
        "total_rows": total_rows,
        "missing_count": missing_count,
        "kpis": kpis,
        "correlations": correlations,
        "influencer_stats": influencer_stats,
    }


def train_sales_model(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> ModelResult:
    """以三個數值廣告通路訓練多元線性迴歸模型並評估表現。"""
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    model = LinearRegression()
    model.fit(X_train, y_train)

    y_test_pred = model.predict(X_test)
    y_full_pred = model.predict(X)

    coefficients = {
        col: float(coef) for col, coef in zip(FEATURE_COLUMNS, model.coef_, strict=True)
    }

    return ModelResult(
        model=model,
        r2_full=float(r2_score(y, y_full_pred)),
        r2_test=float(r2_score(y_test, y_test_pred)),
        rmse_test=float(root_mean_squared_error(y_test, y_test_pred)),
        mae_test=float(mean_absolute_error(y_test, y_test_pred)),
        intercept=float(np.asarray(model.intercept_).item()),
        coefficients=coefficients,
    )


def predict_sales(
    model: LinearRegression, tv: float, radio: float, social: float
) -> float:
    """依各通路預算預測銷售額。"""
    input_df = pd.DataFrame(
        [[tv, radio, social]],
        columns=pd.Index(FEATURE_COLUMNS),
    )
    prediction = model.predict(input_df)
    return float(prediction[0])
