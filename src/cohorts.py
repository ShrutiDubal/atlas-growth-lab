"""Cohort retention and LTV curves."""

from __future__ import annotations

import pandas as pd

from src.paths import PROCESSED


def cohort_retention() -> pd.DataFrame:
    users = pd.read_csv(PROCESSED / "mart_users.csv", parse_dates=["install_date"])
    users["cohort_week"] = users["install_date"].dt.to_period("W").dt.start_time
    cohort = (
        users.groupby("cohort_week")
        .agg(
            cohort_size=("user_id", "count"),
            d7_retention=("d7_retained", "mean"),
            avg_d7_rev=("d7_revenue_usd", "mean"),
            avg_d30_rev=("d30_revenue_usd", "mean"),
            avg_d180_rev=("d180_revenue_usd", "mean"),
        )
        .reset_index()
    )
    cohort["d7_retention"] = (cohort["d7_retention"] * 100).round(1)
    return cohort.sort_values("cohort_week")


def channel_cohort_ltv() -> pd.DataFrame:
    users = pd.read_csv(PROCESSED / "mart_users.csv")
    return (
        users.groupby("attributed_channel")
        .agg(
            users=("user_id", "count"),
            d7_ltv=("d7_revenue_usd", "mean"),
            d30_ltv=("d30_revenue_usd", "mean"),
            d180_ltv=("d180_revenue_usd", "mean"),
            d7_retention=("d7_retained", "mean"),
        )
        .reset_index()
        .assign(d7_retention_pct=lambda d: (d["d7_retention"] * 100).round(1))
        .sort_values("d180_ltv", ascending=False)
    )


def executive_kpis(channel_daily: pd.DataFrame, users: pd.DataFrame) -> dict:
    recent = channel_daily[channel_daily["date"] >= channel_daily["date"].max() - pd.Timedelta(days=27)]
    spend = recent["spend_usd"].sum()
    installs = recent["installs"].sum()
    d7_rev = recent["d7_rev"].sum()
    return {
        "cac_28d": round(spend / installs, 2) if installs else 0,
        "roas_d7_28d": round(d7_rev / spend, 2) if spend else 0,
        "installs_28d": int(installs),
        "spend_28d": round(spend, 0),
        "avg_d180_ltv": round(users["d180_revenue_usd"].mean(), 2),
        "d7_retention_pct": round(users["d7_retained"].mean() * 100, 1),
        "ltv_cac_ratio": round(users["d180_revenue_usd"].mean() / (spend / installs), 2) if installs else 0,
    }
