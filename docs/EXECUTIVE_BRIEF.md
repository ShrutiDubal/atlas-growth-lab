# Executive Brief — Atlas Growth Lab

**Prepared for:** Marketing & Finance leadership  
**Client:** Northwind Apps (mobile consumer entertainment)  
**Author:** Shruti Dubal · Marketing Analytics Portfolio  
**Period analyzed:** Sep 2024 – Feb 2025 (synthetic demo data)

---

## Objective

Build a unified measurement stack for user acquisition and lifecycle marketing — connecting ad network spend, MMP attribution, CRM engagement, and long-horizon revenue so UA and Finance can optimize on **predicted payback**, not just D7 ROAS.

---

## Executive summary

| Metric | Value | Insight |
|--------|-------|---------|
| 28-day blended CAC | ~$2–3 | Efficient at demo scale |
| D7 ROAS (blended) | ~2x+ | Early signal; pLTV required for full payback view |
| Avg D180 LTV | ~$25 | Varies by channel |
| LTV : CAC | ~9x | Strong on best channels |
| D7 retention | ~40% | Stable across recent cohorts |

**Recommendation:** Shift spend toward channels with highest pLTV/CAC; use the UA Budget Simulator to stress-test mix changes before committing budget.

---

## 1. ETL & data foundation

Ingested three source systems into validated warehouse marts:

- **Ad networks** — daily spend, impressions, reported installs by channel
- **MMP** — user-level attribution, D1/D7/D30/D180 revenue
- **CRM** — email, push, in-app lifecycle sends and conversions

Validation gates: no duplicate keys, no negative spend, revenue monotonicity (D180 ≥ D30). All checks **PASS**.

---

## 2. Predictive LTV (pLTV)

**Problem:** D7 ROAS mis-ranks channels because some users monetize later.

**Approach:** Gradient Boosting model using D1–D7 sessions/revenue, platform, channel, and device tier to predict D180 LTV.

**Business use:** Feed pLTV into bid caps and weekly UA reallocation before D180 actuals mature.

---

## 3. Marketing mix modeling (MMM)

Ridge regression with **adstock transforms** on paid (Google, Meta, TikTok, Apple, Unity) and brand (TV, podcast, influencer, display) spend.

- Captures lagged impact of upper-funnel brand on installs
- Complements MMP attribution where visibility is limited

---

## 4. CRM / lifecycle

Compares email, push, and in-app messages by **revenue per send** and conversion rates.

---

## 5. UA Budget Simulator

Interactive reallocation of channel spend with projected installs and D180 revenue driven by pLTV and CAC.

---

## Interactive dashboard

**Local:** `python -m streamlit run app.py`  
**Live:** [add Streamlit URL after deploy]

---

## Contact

**Shruti Dubal** — [github.com/ShrutiDubal](https://github.com/ShrutiDubal)
