"""
Generate realistic synthetic marketing analytics data for a mobile consumer app.

Inspired by public mobile UA / retention datasets (Kaggle mobile behavior, AppsFlyer
sample schemas) but fully synthetic — no external downloads required.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

CHANNELS = ["google_uac", "meta_ads", "tiktok", "apple_search", "unity", "organic"]
GEOS = ["US", "CA", "GB", "DE", "FR", "AU", "JP", "BR", "MX", "IN"]
PLATFORMS = ["ios", "android"]
CRM_CHANNELS = ["email", "push", "in_app"]


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def generate_ad_spend(installs: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """Derive ad spend from attributed installs so CAC/ROAS stay realistic."""
    rng = _rng(seed)
    inst = installs.copy()
    inst["install_date"] = pd.to_datetime(inst["install_date"])
    daily = (
        inst[inst["attributed_channel"] != "organic"]
        .groupby(["install_date", "attributed_channel"])
        .size()
        .reset_index(name="installs")
        .rename(columns={"install_date": "date", "attributed_channel": "channel"})
    )
    base_cpi = {
        "google_uac": 2.8,
        "meta_ads": 3.1,
        "tiktok": 2.2,
        "apple_search": 4.5,
        "unity": 1.9,
    }
    rows = []
    for _, r in daily.iterrows():
        cpi = base_cpi[r["channel"]] * rng.uniform(0.9, 1.1)
        spend = r["installs"] * cpi
        rows.append(
            {
                "date": r["date"].date(),
                "channel": r["channel"],
                "spend_usd": round(spend, 2),
                "reported_installs": int(r["installs"]),
                "impressions": int(r["installs"] * rng.integers(90, 130)),
                "clicks": int(r["installs"] * rng.integers(4, 7)),
            }
        )
    return pd.DataFrame(rows)


def generate_mmp_installs(n_users: int, start: str, days: int, seed: int = 42) -> pd.DataFrame:
    rng = _rng(seed + 1)
    dates = pd.date_range(start, periods=days, freq="D")
    weights = np.array([0.24, 0.30, 0.20, 0.14, 0.12])
    channels = CHANNELS[:-1]  # exclude organic from paid mix; add organic separately

    rows = []
    for i in range(n_users):
        install_date = pd.Timestamp(rng.choice(dates))
        ch = rng.choice(channels, p=weights)
        if rng.random() < 0.08:
            ch = "organic"
        geo = rng.choice(GEOS, p=[0.35, 0.08, 0.1, 0.08, 0.07, 0.06, 0.06, 0.08, 0.06, 0.06])
        platform = rng.choice(PLATFORMS, p=[0.58, 0.42])
        quality = rng.beta(2.5, 5)  # latent user quality 0-1
        d7_active = rng.random() < (0.22 + quality * 0.55)

        d1_sessions = max(0, int(rng.poisson(2.5 + quality * 4)))
        d1_revenue = round(max(0, rng.gamma(1.2 + quality * 2, 1.8)), 2)
        d7_sessions = d1_sessions + (max(0, int(rng.poisson(5 + quality * 8))) if d7_active else 0)
        d7_revenue = round(d1_revenue + (max(0, rng.gamma(2 + quality * 3, 2.5)) if d7_active else 0), 2)
        d30_revenue = round(d7_revenue * (1.4 + quality * 0.8) + rng.normal(0, 0.5), 2)
        d30_revenue = max(d7_revenue, d30_revenue)
        d180_revenue = round(d30_revenue * (1.8 + quality * 1.2) + rng.normal(0, 1.2), 2)
        d180_revenue = max(d30_revenue, d180_revenue)

        rows.append(
            {
                "user_id": f"u_{i:06d}",
                "install_date": install_date.date(),
                "attributed_channel": ch,
                "campaign_id": f"{ch}_{rng.integers(100, 999)}",
                "geo": geo,
                "platform": platform,
                "device_tier": rng.choice(["low", "mid", "high"], p=[0.25, 0.45, 0.30]),
                "d1_sessions": d1_sessions,
                "d1_revenue_usd": d1_revenue,
                "d7_sessions": d7_sessions,
                "d7_revenue_usd": d7_revenue,
                "d7_retained": int(d7_active),
                "d30_revenue_usd": d30_revenue,
                "d180_revenue_usd": d180_revenue,
                "quality_score": round(quality, 4),
            }
        )
    return pd.DataFrame(rows)


def generate_crm_events(installs: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    rng = _rng(seed + 2)
    rows = []
    for _, u in installs.iterrows():
        n_events = rng.integers(0, 6)
        base_date = pd.Timestamp(u["install_date"])
        for _ in range(n_events):
            channel = rng.choice(CRM_CHANNELS)
            send_date = base_date + pd.Timedelta(days=int(rng.integers(1, 45)))
            opened = rng.random() < (0.22 if channel == "email" else 0.35)
            converted = opened and rng.random() < 0.12
            rows.append(
                {
                    "user_id": u["user_id"],
                    "send_date": send_date.date(),
                    "crm_channel": channel,
                    "campaign_name": f"lifecycle_{channel}_{rng.integers(1, 8)}",
                    "opened": int(opened),
                    "converted": int(converted),
                    "revenue_usd": round(rng.gamma(2, 3.5), 2) if converted else 0.0,
                }
            )
    return pd.DataFrame(rows)


def generate_brand_spend(start: str, days: int, seed: int = 42) -> pd.DataFrame:
    """Upper-funnel / brand spend for MMM (TV, podcast, influencer)."""
    rng = _rng(seed + 4)
    dates = pd.date_range(start, periods=days, freq="D")
    rows = []
    for d in dates:
        for channel in ["tv", "podcast", "influencer", "display_brand"]:
            base = {"tv": 1200, "podcast": 400, "influencer": 650, "display_brand": 800}[channel]
            spend = base * rng.uniform(0.7, 1.3)
            rows.append({"date": d.date(), "brand_channel": channel, "spend_usd": round(spend, 2)})
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=8500)
    parser.add_argument("--days", type=int, default=180)
    parser.add_argument("--start", default="2024-09-01")
    args = parser.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)

    installs = generate_mmp_installs(args.users, args.start, args.days)
    ad = generate_ad_spend(installs)
    crm = generate_crm_events(installs)
    brand = generate_brand_spend(args.start, args.days)

    ad.to_csv(RAW / "ad_network_daily.csv", index=False)
    installs.to_csv(RAW / "mmp_installs.csv", index=False)
    crm.to_csv(RAW / "crm_events.csv", index=False)
    brand.to_csv(RAW / "brand_spend_daily.csv", index=False)

    print(f"Wrote {len(ad):,} ad rows, {len(installs):,} users, {len(crm):,} CRM events to {RAW}")


if __name__ == "__main__":
    main()
