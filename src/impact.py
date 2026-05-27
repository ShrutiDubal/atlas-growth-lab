"""Headline business impact metrics for portfolio storytelling."""

from __future__ import annotations

import pandas as pd

from src.budget_optimizer import (
    PAID_CHANNELS,
    channel_efficiency,
    current_spend_mix,
    optimal_mix_toward_pltv,
    simulate_reallocation,
)
from src.cohorts import executive_kpis
from src.pltv import channel_pltv_summary


def _monthly_ua_budget(channel_daily: pd.DataFrame) -> float:
    recent = channel_daily.copy()
    recent["date"] = pd.to_datetime(recent["date"])
    cutoff = recent["date"].max() - pd.Timedelta(days=27)
    spend_28d = recent.loc[recent["date"] >= cutoff, "spend_usd"].sum()
    return float(spend_28d * (30 / 28))


def build_impact_story(
    users: pd.DataFrame,
    channel_daily: pd.DataFrame,
    monthly_budget: float | None = None,
) -> dict:
    kpis = executive_kpis(channel_daily, users)
    monthly_budget = monthly_budget or _monthly_ua_budget(channel_daily)
    current = current_spend_mix(channel_daily)
    target = optimal_mix_toward_pltv(users, channel_daily)
    # Credible shift: 60% toward pLTV-optimal, 40% current (not full reallocation)
    optimal = {
        ch: 0.6 * target.get(ch, 0) + 0.4 * current.get(ch, 0) for ch in PAID_CHANNELS
    }
    total = sum(optimal.values())
    optimal = {ch: v / total for ch, v in optimal.items()}
    sim = simulate_reallocation(users, channel_daily, optimal, monthly_budget)
    eff = channel_efficiency(users, channel_daily)

    best = eff.iloc[0]
    worst = eff.iloc[-1]

    return {
        "kpis": kpis,
        "monthly_budget": monthly_budget,
        "incremental_d180_quarter": sim["incremental_d180_revenue"] * 3,
        "incremental_installs_month": sim["incremental_installs"],
        "best_channel": best["channel"],
        "best_pltv_roas": best["pltv_roas"],
        "worst_channel": worst["channel"],
        "optimal_mix": optimal,
        "simulation": sim,
        "pltv_r2_note": "pLTV model ranks channels 2–3 weeks before D180 actuals",
    }


def executive_summary_markdown(story: dict) -> str:
    k = story["kpis"]
    return f"""# Atlas Growth Lab — Executive Summary

**Author:** Shruti Dubal | **Client:** Northwind Apps (demo) | **Stack:** Python · SQL · BigQuery-style marts · Streamlit

## Headline metrics (last 28 days)
| Metric | Value |
|--------|-------|
| Blended CAC | ${k['cac_28d']:.2f} |
| D7 ROAS | {k['roas_d7_28d']:.2f}x |
| Avg D180 LTV | ${k['avg_d180_ltv']:.2f} |
| LTV : CAC | {k['ltv_cac_ratio']:.1f}x |
| D7 retention | {k['d7_retention_pct']:.1f}% |

## Recommended action
Reallocate UA spend toward **{story['best_channel']}** (highest pLTV/CAC). pLTV-guided mix vs. current spend projects **+${story['incremental_d180_quarter']:,.0f}** incremental D180 revenue over the next quarter.

## Capabilities demonstrated
- ETL from ad networks, MMP, CRM → validated warehouse marts
- Predictive LTV (D7 → D180) for early UA optimization
- Marketing mix modeling (paid + brand, adstock)
- UA budget simulator · CRM lifecycle analytics · AI copilot
"""
