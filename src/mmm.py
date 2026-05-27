"""Lightweight marketing mix modeling with adstock transforms."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score

from src.paths import PROCESSED

PAID_CHANNELS = ["google_uac", "meta_ads", "tiktok", "apple_search", "unity"]
BRAND_CHANNELS = ["tv", "podcast", "influencer", "display_brand"]


def adstock(series: pd.Series, decay: float = 0.6) -> pd.Series:
    out = np.zeros(len(series))
    for i, v in enumerate(series.values):
        out[i] = v + (out[i - 1] * decay if i > 0 else 0)
    return pd.Series(out, index=series.index)


def build_mmm_matrix() -> tuple[pd.DataFrame, pd.Series]:
    channel = pd.read_csv(PROCESSED / "mart_channel_daily.csv", parse_dates=["date"])
    brand = pd.read_csv(PROCESSED / "mart_brand_spend.csv", parse_dates=["date"])

    paid = channel[channel["channel"].isin(PAID_CHANNELS)].groupby("date")["spend_usd"].sum()
    daily = pd.DataFrame(index=sorted(channel["date"].unique()))
    daily.index = pd.to_datetime(daily.index)

    for ch in PAID_CHANNELS:
        s = channel[channel["channel"] == ch].set_index("date")["spend_usd"].reindex(daily.index, fill_value=0)
        daily[f"paid_{ch}"] = adstock(s, decay=0.55)

    brand_pivot = brand.pivot_table(index="date", columns="brand_channel", values="spend_usd", aggfunc="sum")
    brand_pivot.index = pd.to_datetime(brand_pivot.index)
    for ch in BRAND_CHANNELS:
        if ch in brand_pivot.columns:
            s = brand_pivot[ch].reindex(daily.index, fill_value=0)
        else:
            s = pd.Series(0.0, index=daily.index)
        daily[f"brand_{ch}"] = adstock(s, decay=0.45)

    installs = channel.groupby("date")["installs"].sum().reindex(daily.index, fill_value=0)
    daily["installs"] = installs
    daily["trend"] = np.arange(len(daily))
    daily["dow"] = daily.index.dayofweek

    y = daily["installs"]
    X = daily.drop(columns=["installs"])
    return X, y


def fit_mmm(alpha: float = 1.0) -> dict:
    X, y = build_mmm_matrix()
    model = Ridge(alpha=alpha)
    model.fit(X, y)
    preds = model.predict(X)

    coef = pd.DataFrame({"feature": X.columns, "coefficient": model.coef_}).sort_values(
        "coefficient", ascending=False
    )
    return {
        "r2": float(r2_score(y, preds)),
        "coefficients": coef,
        "actual_vs_pred": pd.DataFrame({"date": X.index, "actual_installs": y.values, "predicted_installs": preds}),
        "total_contribution": coef.assign(abs_coef=lambda d: d["coefficient"].abs()).sort_values("abs_coef", ascending=False),
    }


def channel_roi_from_mmm() -> pd.DataFrame:
    channel = pd.read_csv(PROCESSED / "mart_channel_daily.csv")
    agg = (
        channel.groupby("channel")
        .agg(spend_usd=("spend_usd", "sum"), installs=("installs", "sum"), d7_rev=("d7_rev", "sum"))
        .reset_index()
    )
    agg["cac"] = agg["spend_usd"] / agg["installs"].replace(0, np.nan)
    agg["d7_roas"] = agg["d7_rev"] / agg["spend_usd"].replace(0, np.nan)
    return agg.sort_values("d7_roas", ascending=False)
