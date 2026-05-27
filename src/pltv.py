"""Predictive LTV modeling from early user signals."""

from __future__ import annotations

from dataclasses import dataclass

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from src.paths import MODELS, PROCESSED

FEATURES = [
    "d1_sessions",
    "d1_revenue_usd",
    "d7_sessions",
    "d7_revenue_usd",
    "platform_ios",
    "channel_meta",
    "channel_google",
    "channel_tiktok",
    "device_high",
]


@dataclass
class PLTVResult:
    mae: float
    r2: float
    feature_importance: pd.DataFrame
    sample_predictions: pd.DataFrame


def _encode_users(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["platform_ios"] = (out["platform"] == "ios").astype(int)
    out["channel_meta"] = (out["attributed_channel"] == "meta_ads").astype(int)
    out["channel_google"] = (out["attributed_channel"] == "google_uac").astype(int)
    out["channel_tiktok"] = (out["attributed_channel"] == "tiktok").astype(int)
    out["device_high"] = (out["device_tier"] == "high").astype(int)
    return out


def train_pltv(test_size: float = 0.2, random_state: int = 42) -> PLTVResult:
    MODELS.mkdir(parents=True, exist_ok=True)
    users = pd.read_csv(PROCESSED / "mart_users.csv")
    users = _encode_users(users)

    X = users[FEATURES]
    y = users["d180_revenue_usd"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=random_state)

    model = GradientBoostingRegressor(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.08,
        random_state=random_state,
    )
    model.fit(X_train, y_train)
    preds = model.predict(X_test)

    mae = float(mean_absolute_error(y_test, preds))
    r2 = float(r2_score(y_test, preds))

    importance = pd.DataFrame({"feature": FEATURES, "importance": model.feature_importances_}).sort_values(
        "importance", ascending=False
    )

    sample = X_test.copy()
    sample["actual_d180"] = y_test.values
    sample["predicted_d180"] = preds
    sample["error_usd"] = sample["predicted_d180"] - sample["actual_d180"]

    joblib.dump(model, MODELS / "pltv_gb_model.joblib")
    importance.to_csv(MODELS / "pltv_feature_importance.csv", index=False)
    sample.head(200).to_csv(MODELS / "pltv_holdout_sample.csv", index=False)

    return PLTVResult(mae=mae, r2=r2, feature_importance=importance, sample_predictions=sample.head(200))


def score_users(df: pd.DataFrame) -> np.ndarray:
    model = joblib.load(MODELS / "pltv_gb_model.joblib")
    encoded = _encode_users(df)
    return model.predict(encoded[FEATURES])


def channel_pltv_summary(users: pd.DataFrame) -> pd.DataFrame:
    if "predicted_d180" not in users.columns:
        users = users.copy()
        users["predicted_d180"] = score_users(users)
    summary = (
        users.groupby("attributed_channel")
        .agg(
            users=("user_id", "count"),
            avg_d7=("d7_revenue_usd", "mean"),
            avg_pltv=("predicted_d180", "mean"),
            avg_actual_d180=("d180_revenue_usd", "mean"),
        )
        .reset_index()
    )
    summary["pltv_d7_ratio"] = summary["avg_pltv"] / summary["avg_d7"].replace(0, np.nan)
    return summary.sort_values("avg_pltv", ascending=False)


if __name__ == "__main__":
    result = train_pltv()
    print(f"pLTV model — MAE: ${result.mae:.2f}, R²: {result.r2:.3f}")
