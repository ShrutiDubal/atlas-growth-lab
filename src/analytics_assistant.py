"""Analytics copilot — executive-friendly answers over live metrics."""

from __future__ import annotations

import re

import pandas as pd

from src.budget_optimizer import channel_efficiency
from src.cohorts import channel_cohort_ltv, executive_kpis
from src.executive_copy import opening_brief
from src.mmm import channel_roi_from_mmm, fit_mmm
from src.pltv import channel_pltv_summary


def _match(question: str, patterns: list[str]) -> bool:
    q = question.lower()
    return any(re.search(p, q) for p in patterns)


def answer_question(
    question: str,
    channel_daily: pd.DataFrame,
    users: pd.DataFrame,
    story: dict | None = None,
) -> str:
    q = question.strip()
    if not q:
        return "Try a suggested question below, or type your own."

    if story and _match(q, [r"summary", r"executive", r"30.second", r"overview", r"headline"]):
        return opening_brief(story)

    kpis = executive_kpis(channel_daily, users)

    if _match(q, [r"cac", r"acquisition cost", r"cost per", r"new user cost", r"how much.*user"]):
        return (
            f"**Cost per new user (last 28 days): ${kpis['cac_28d']:.2f}**  \n"
            f"You brought in **{kpis['installs_28d']:,}** users on **${kpis['spend_28d']:,.0f}** of ad spend.  \n"
            f"*Technical: blended CAC across paid channels.*"
        )

    if _match(q, [r"roas", r"return on ad", r"week.1", r"first week"]):
        roi = channel_roi_from_mmm()
        best = roi.iloc[0]
        return (
            f"**Week-1 return on ad spend: {kpis['roas_d7_28d']:.2f}×** — for every $1 spent, you earned about "
            f"${kpis['roas_d7_28d']:.2f} in the first 7 days.  \n"
            f"Best channel on this short window: **{best['channel'].replace('_', ' ').title()}** ({best['d7_roas']:.2f}×).  \n"
            f"*Note: week-1 results can mis-rank channels; check 6-month value forecasts too.*"
        )

    if _match(q, [r"pltv", r"predicted", r"lifetime", r"6.month", r"valuable user", r"best channel"]):
        pltv = channel_pltv_summary(users)
        top = pltv.iloc[0]
        return (
            f"**Average 6-month value per user: ${kpis['avg_d180_ltv']:.2f}**  \n"
            f"**Value vs. cost: {kpis['ltv_cac_ratio']:.1f}×** (healthy when well above 1×).  \n"
            f"**Highest-value channel (forecast): {top['attributed_channel'].replace('_', ' ').title()}** "
            f"at ~${top['avg_pltv']:.2f} predicted per user.  \n"
            f"*Technical: pLTV model using week-one behavior.*"
        )

    if _match(q, [r"shift", r"budget", r"allocate", r"spend", r"where should"]):
        eff = channel_efficiency(users, channel_daily)
        top = eff.iloc[0]
        bottom = eff.iloc[-1]
        return (
            f"**Recommendation:** Shift spend toward **{top['channel'].replace('_', ' ').title()}** — "
            f"highest predicted long-term return per dollar ({top['pltv_roas']:.1f}×).  \n"
            f"**Deprioritize (vs. long-term value):** **{bottom['channel'].replace('_', ' ').title()}**.  \n"
            f"Use **Budget Playground** to model exact % moves before committing.  \n"
            f"*Optimal mix available via one-click in that tab.*"
        )

    if _match(q, [r"healthy", r"overall", r"doing well", r"performance"]):
        health = "strong" if kpis["ltv_cac_ratio"] >= 5 else "moderate" if kpis["ltv_cac_ratio"] >= 2 else "tight"
        return (
            f"**Overall marketing health: {health}**  \n"
            f"- Cost per user: **${kpis['cac_28d']:.2f}**  \n"
            f"- 6-month value per user: **${kpis['avg_d180_ltv']:.2f}**  \n"
            f"- Users active after 7 days: **{kpis['d7_retention_pct']:.0f}%**  \n"
            f"Focus on channels with the best *long-term* value, not just week-one ROAS."
        )

    if _match(q, [r"mmm", r"marketing mix", r"brand", r"tv", r"influencer"]):
        mmm = fit_mmm()
        top = mmm["coefficients"].head(3)
        drivers = ", ".join(r.feature.replace("_", " ") for r in top.itertuples())
        return (
            f"**Paid + brand marketing together explain installs well** (model fit R² = {mmm['r2']:.0%}).  \n"
            f"Top drivers recently: {drivers}.  \n"
            f"*Brand spend (TV, podcasts, influencers) can lift installs even when app attribution is incomplete.*"
        )

    if _match(q, [r"retention", r"come back", r"cohort", r"stick"]):
        return (
            f"**{kpis['d7_retention_pct']:.0f}%** of new users are still active one week after install.  \n"
            f"See **User Trends** for weekly cohort detail."
        )

    if _match(q, [r"email", r"push", r"crm", r"lifecycle"]):
        return (
            "**Lifecycle messages** (email, push, in-app) are tracked in the **Lifecycle** tab — "
            "sorted by revenue per message sent. Push often wins on re-engagement in this demo."
        )

    if _match(q, [r"tiktok", r"meta", r"google", r"channel"]):
        ch = channel_cohort_ltv()
        lines = [
            f"• **{r.attributed_channel.replace('_', ' ').title()}**: "
            f"6-mo value ${r.d180_ltv:.2f}, {r.d7_retention_pct:.0f}% still active at day 7"
            for r in ch.head(5).itertuples()
        ]
        return "**Channel scorecard:**\n\n" + "\n".join(lines)

    return (
        "I can answer questions about **cost per user**, **where to spend**, **channel quality**, "
        "**brand vs paid**, and **overall health**.  \n"
        "Try: *\"Give me a 30-second executive summary\"* or *\"Where should we shift ad budget?\"*"
    )


SUGGESTED_QUESTIONS = [
    "Give me a 30-second executive summary.",
    "What does a new user cost us right now?",
    "Where should we shift ad budget next month?",
    "Which ad channel brings the most valuable users?",
    "How healthy is our marketing spend overall?",
]
