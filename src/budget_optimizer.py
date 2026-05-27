"""UA budget reallocation simulator driven by pLTV and CAC."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.pltv import channel_pltv_summary

PAID_CHANNELS = ["google_uac", "meta_ads", "tiktok", "apple_search", "unity"]


def channel_efficiency(users: pd.DataFrame, channel_daily: pd.DataFrame) -> pd.DataFrame:
    pltv = channel_pltv_summary(users).rename(columns={"attributed_channel": "channel"})
    spend = (
        channel_daily[channel_daily["channel"].isin(PAID_CHANNELS)]
        .groupby("channel")
        .agg(spend_usd=("spend_usd", "sum"), installs=("installs", "sum"), d7_rev=("d7_rev", "sum"))
        .reset_index()
    )
    merged = spend.merge(pltv, on="channel", how="inner")
    merged["cac"] = merged["spend_usd"] / merged["installs"].replace(0, np.nan)
    merged["d7_roas"] = merged["d7_rev"] / merged["spend_usd"].replace(0, np.nan)
    merged["pltv_roas"] = merged["avg_pltv"] / merged["cac"].replace(0, np.nan)
    merged["efficiency_score"] = merged["pltv_roas"]
    return merged.sort_values("efficiency_score", ascending=False)


def current_spend_mix(channel_daily: pd.DataFrame) -> dict[str, float]:
    spend = (
        channel_daily[channel_daily["channel"].isin(PAID_CHANNELS)]
        .groupby("channel")["spend_usd"]
        .sum()
    )
    total = spend.sum()
    return {ch: float(spend.get(ch, 0) / total) if total else 1 / len(PAID_CHANNELS) for ch in PAID_CHANNELS}


def simulate_reallocation(
    users: pd.DataFrame,
    channel_daily: pd.DataFrame,
    weights: dict[str, float],
    monthly_budget: float,
) -> dict:
    eff = channel_efficiency(users, channel_daily).set_index("channel")
    w = pd.Series(weights).reindex(PAID_CHANNELS).fillna(0)
    w = w / w.sum() if w.sum() else w * 0 + 1 / len(PAID_CHANNELS)

    rows = []
    total_installs = 0.0
    total_pltv_value = 0.0
    for ch in PAID_CHANNELS:
        if ch not in eff.index:
            continue
        cac = float(eff.loc[ch, "cac"])
        pltv = float(eff.loc[ch, "avg_pltv"])
        spend = monthly_budget * w[ch]
        installs = spend / cac if cac else 0
        pltv_value = installs * pltv
        total_installs += installs
        total_pltv_value += pltv_value
        rows.append(
            {
                "channel": ch,
                "weight_pct": w[ch] * 100,
                "spend_usd": spend,
                "projected_installs": installs,
                "projected_d180_revenue": pltv_value,
                "cac": cac,
                "avg_pltv": pltv,
                "pltv_roas": pltv / cac if cac else 0,
            }
        )

    baseline_mix = current_spend_mix(channel_daily)
    baseline_rows = []
    b_installs = 0.0
    b_pltv = 0.0
    for ch in PAID_CHANNELS:
        if ch not in eff.index:
            continue
        cac = float(eff.loc[ch, "cac"])
        pltv = float(eff.loc[ch, "avg_pltv"])
        spend = monthly_budget * baseline_mix[ch]
        inst = spend / cac if cac else 0
        b_installs += inst
        b_pltv += inst * pltv
        baseline_rows.append({"channel": ch, "spend_usd": spend, "projected_installs": inst, "projected_d180_revenue": inst * pltv})

    blended_cac = monthly_budget / total_installs if total_installs else 0
    baseline_cac = monthly_budget / b_installs if b_installs else 0

    return {
        "channels": pd.DataFrame(rows),
        "baseline_channels": pd.DataFrame(baseline_rows),
        "monthly_budget": monthly_budget,
        "projected_installs": total_installs,
        "projected_d180_revenue": total_pltv_value,
        "blended_cac": blended_cac,
        "blended_pltv_roas": total_pltv_value / monthly_budget if monthly_budget else 0,
        "baseline_installs": b_installs,
        "baseline_d180_revenue": b_pltv,
        "baseline_cac": baseline_cac,
        "incremental_d180_revenue": total_pltv_value - b_pltv,
        "incremental_installs": total_installs - b_installs,
    }


def optimal_mix_toward_pltv(users: pd.DataFrame, channel_daily: pd.DataFrame) -> dict[str, float]:
    """Shift spend toward channels with highest pLTV/CAC (demo recommendation)."""
    eff = channel_efficiency(users, channel_daily)
    scores = eff.set_index("channel")["efficiency_score"]
    scores = scores.reindex(PAID_CHANNELS).fillna(scores.min())
    shifted = scores**1.8
    shifted = shifted / shifted.sum()
    return shifted.to_dict()
