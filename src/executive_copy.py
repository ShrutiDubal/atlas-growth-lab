"""Executive-friendly labels and briefing copy."""

from __future__ import annotations

METRICS = {
    "cac": ("Cost per new user", "Ad spend ÷ installs (last 28 days)"),
    "roas_d7": ("Week-1 return on ad spend", "Revenue in first 7 days ÷ ad spend"),
    "ltv180": ("6-month user value", "Average revenue per user by day 180"),
    "ltv_cac": ("Value vs. acquisition cost", "Long-term revenue per $1 spent acquiring the user"),
    "retention": ("Users still active after 7 days", "Share of new users who return in week one"),
}

EXECUTIVE_QUESTIONS = [
    "Give me a 30-second executive summary.",
    "What does a new user cost us right now?",
    "Where should we shift ad budget next month?",
    "Which ad channel brings the most valuable users?",
    "How healthy is our marketing spend overall?",
]


def opening_brief(story: dict) -> str:
    k = story["kpis"]
    best = story["best_channel"].replace("_", " ").title()
    worst = story["worst_channel"].replace("_", " ").title()
    uplift = story["incremental_d180_quarter"]
    return f"""**Good news:** Your average user is worth about **${k['avg_d180_ltv']:.0f}** over six months, and you earn roughly **{k['ltv_cac_ratio']:.0f}×** that back for every dollar spent acquiring them.

**Watch out:** Week-one ad results favor **{worst}**, but longer-term forecasts favor **{best}**. If you only optimize on early returns, you may under-invest in your best channels.

**Opportunity:** A smarter budget mix could add about **${uplift:,.0f}** in predicted 6-month revenue next quarter (demo forecast).

*Ask a follow-up below — or open **Budget Playground** to model spend changes.*"""
