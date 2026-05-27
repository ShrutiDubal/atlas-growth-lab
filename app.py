"""
Atlas Growth Lab — mobile consumer marketing measurement platform.

Portfolio demo: ETL, pLTV, MMM, UA budget optimization, CRM lifecycle, AI copilot.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.analytics_assistant import SUGGESTED_QUESTIONS, answer_question  # noqa: E402
from src.executive_copy import METRICS, opening_brief  # noqa: E402
from src.budget_optimizer import (  # noqa: E402
    PAID_CHANNELS,
    channel_efficiency,
    current_spend_mix,
    optimal_mix_toward_pltv,
    simulate_reallocation,
)
from src.cohorts import channel_cohort_ltv, cohort_retention, executive_kpis  # noqa: E402
from src.impact import build_impact_story, executive_summary_markdown  # noqa: E402
from src.crm import crm_channel_summary  # noqa: E402
from src.mmm import channel_roi_from_mmm, fit_mmm  # noqa: E402
from src.pltv import channel_pltv_summary, train_pltv  # noqa: E402
from src.paths import DOCS, MODELS, PROCESSED, ROOT  # noqa: E402


def ensure_data_ready() -> bool:
    required = [
        PROCESSED / "mart_channel_daily.csv",
        PROCESSED / "mart_users.csv",
        PROCESSED / "mart_brand_spend.csv",
        MODELS / "pltv_gb_model.joblib",
    ]
    if all(p.exists() for p in required):
        return True
    with st.spinner("First-time setup: generating data and training models…"):
        import subprocess

        subprocess.check_call([sys.executable, str(ROOT / "scripts" / "run_pipeline.py")])
    return all(p.exists() for p in required)


st.set_page_config(
    page_title="Atlas Growth Lab | Marketing Measurement",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles():
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Instrument Sans', sans-serif; }
[data-testid="stAppViewContainer"] {
    background: radial-gradient(ellipse at 15% -10%, #2d1b69 0%, #0a0e17 42%, #060910 100%);
}
[data-testid="stSidebar"] { background: #0a1020; border-right: 1px solid #243049; }
.hero {
    background: linear-gradient(120deg, rgba(108,92,231,0.35) 0%, rgba(0,206,201,0.12) 55%, rgba(10,14,23,0) 100%);
    border: 1px solid rgba(108,92,231,0.45);
    border-radius: 16px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1rem;
}
.hero h1 { margin: 0; font-size: 2rem; color: #f8fafc; }
.hero p { color: #94a3b8; margin: 0.4rem 0 0; font-size: 1.02rem; }
.metric-card {
    background: linear-gradient(145deg, #141c2e 0%, #1a2740 100%);
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 1rem 1.15rem;
    min-height: 96px;
}
.metric-label { color: #94a3b8; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.07em; }
.metric-value { color: #f1f5f9; font-size: 1.55rem; font-weight: 700; line-height: 1.2; }
.impact-pill {
    display: inline-block;
    background: rgba(0,206,201,0.15);
    border: 1px solid rgba(0,206,201,0.45);
    color: #5eead4;
    padding: 0.35rem 0.75rem;
    border-radius: 999px;
    font-size: 0.85rem;
    margin-right: 0.5rem;
}
.skill-tag {
    display: inline-block;
    background: #1e293b;
    border: 1px solid #334155;
    color: #cbd5e1;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
    font-size: 0.75rem;
    margin: 0.15rem 0.2rem 0.15rem 0;
}
.copilot-hero {
    background: linear-gradient(135deg, rgba(108,92,231,0.4) 0%, rgba(0,206,201,0.2) 100%);
    border: 1px solid rgba(167,139,250,0.5);
    border-radius: 18px;
    padding: 1.5rem 1.75rem;
    margin-bottom: 1.25rem;
}
.copilot-hero h2 { margin: 0; color: #f8fafc; font-size: 1.5rem; }
.copilot-hero p { color: #cbd5e1; margin: 0.5rem 0 0; line-height: 1.5; }
.chat-bubble {
    background: #1a2332;
    border-left: 4px solid #6c5ce7;
    border-radius: 0 12px 12px 0;
    padding: 1.1rem 1.25rem;
    margin: 1rem 0;
    color: #e2e8f0;
    line-height: 1.55;
    font-size: 1.02rem;
}
</style>
""",
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, sub: str = ""):
    sub_html = f'<div style="color:#5eead4;font-size:0.8rem;margin-top:0.25rem">{sub}</div>' if sub else ""
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def render_kpi_row(kpis: dict):
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card(METRICS["cac"][0], f"${kpis['cac_28d']:.2f}", METRICS["cac"][1])
    with c2:
        metric_card(METRICS["roas_d7"][0], f"{kpis['roas_d7_28d']:.2f}×", METRICS["roas_d7"][1])
    with c3:
        metric_card(METRICS["ltv180"][0], f"${kpis['avg_d180_ltv']:.2f}", METRICS["ltv180"][1])
    with c4:
        metric_card(METRICS["ltv_cac"][0], f"{kpis['ltv_cac_ratio']:.1f}×", METRICS["ltv_cac"][1])
    with c5:
        metric_card(METRICS["retention"][0], f"{kpis['d7_retention_pct']:.0f}%", METRICS["retention"][1])


@st.cache_data
def load_tables():
    channel = pd.read_csv(PROCESSED / "mart_channel_daily.csv", parse_dates=["date"])
    users = pd.read_csv(PROCESSED / "mart_users.csv", parse_dates=["install_date"])
    crm = pd.read_csv(PROCESSED / "mart_crm_daily.csv", parse_dates=["date"])
    validation = pd.read_csv(PROCESSED / "etl_validation_log.csv")
    return channel, users, crm, validation


@st.cache_resource
def load_pltv():
    return train_pltv()


def tab_copilot(channel, users, story):
    st.markdown(
        """
<div class="copilot-hero">
  <h2>✨ Ask Atlas — your marketing analyst</h2>
  <p>No SQL, no jargon. Click a question or type your own. Answers pull from live ad, install, and lifecycle data.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    if "copilot_initialized" not in st.session_state:
        st.session_state.copilot_initialized = True
        st.session_state.assistant_q = "Give me a 30-second executive summary."

    st.markdown("##### Popular questions")
    qcols = st.columns(len(SUGGESTED_QUESTIONS))
    for col, q in zip(qcols, SUGGESTED_QUESTIONS):
        with col:
            if st.button(q, key=f"copilot_q_{q[:20]}", use_container_width=True):
                st.session_state.assistant_q = q

    question = st.text_input(
        "Or ask your own",
        value=st.session_state.get("assistant_q", ""),
        placeholder="e.g. Where should we shift budget next month?",
    )
    if question:
        answer = answer_question(question, channel, users, story=story)
        st.markdown("#### Atlas")
        st.markdown(answer)

    st.markdown("---")
    st.caption("Tip: Open **Budget Playground** to model spend changes, or **Scorecard** for charts.")
    st.markdown("##### At a glance")
    render_kpi_row(story["kpis"])


def tab_overview(story: dict, users, channel):
    st.markdown("### What the charts show")
    st.caption("Cost per user on the x-axis, predicted 6-month value on the y-axis — aim for top-left (cheap + valuable).")
    left, right = st.columns([1.1, 1])
    with left:
        eff = channel_efficiency(users, channel)
        fig = px.scatter(
            eff,
            x="cac",
            y="avg_pltv",
            size="installs",
            color="channel",
            hover_name="channel",
            labels={"cac": "Cost per user ($)", "avg_pltv": "Predicted 6-mo value ($)"},
            title="Bigger bubble = more users from that channel",
        )
        fig.add_hline(y=story["kpis"]["avg_d180_ltv"], line_dash="dot", line_color="#64748b")
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=400)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        sim = story["simulation"]
        st.success(
            f"**Smarter budget mix (demo forecast)**  \n"
            f"About **+${sim['incremental_d180_revenue']:,.0f}/month** in 6-month user revenue · "
            f"**+{sim['incremental_installs']:,.0f}** new users/month"
        )
        with st.expander("Technical: data & methods (for analysts)"):
            st.markdown(
                "Ad + MMP + CRM → validated tables → pLTV · MMM · budget simulator · copilot  \n"
                "Built by **Shruti Dubal** — portfolio demo on synthetic Northwind Apps data."
            )
        ch = channel_cohort_ltv()
        fig2 = go.Figure()
        for col, color, name in [
            ("d7_ltv", "#00cec9", "D7"),
            ("d30_ltv", "#6c5ce7", "D30"),
            ("d180_ltv", "#feca57", "D180"),
        ]:
            fig2.add_trace(go.Scatter(x=ch["attributed_channel"], y=ch[col], mode="lines+markers", name=name, line=dict(color=color)))
        fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=320, title="LTV maturity curve by channel")
        st.plotly_chart(fig2, use_container_width=True)


def tab_ua_simulator(users, channel):
    st.subheader("Budget Playground")
    st.caption("Slide budget between channels — see estimated new users and 6-month revenue. Built for leadership working sessions.")

    from src.impact import _monthly_ua_budget

    default_budget = int(_monthly_ua_budget(channel))
    budget = st.slider("Monthly UA budget ($)", 1_000, 50_000, default_budget, step=500)
    mix = current_spend_mix(channel)

    if "ua_weights" not in st.session_state:
        st.session_state.ua_weights = mix

    btn1, btn2, btn3 = st.columns(3)
    if btn1.button("Reset to current spend mix", use_container_width=True):
        st.session_state.ua_weights = current_spend_mix(channel)
    if btn2.button("✨ Apply recommended mix", type="primary", use_container_width=True):
        st.session_state.ua_weights = optimal_mix_toward_pltv(users, channel)
    if btn3.button("Shift 15% from Meta → top pLTV channel", use_container_width=True):
        w = dict(st.session_state.ua_weights)
        donor, receiver = "meta_ads", channel_efficiency(users, channel).iloc[0]["channel"]
        shift = min(0.15, w.get(donor, 0))
        w[donor] = w.get(donor, 0) - shift
        w[receiver] = w.get(receiver, 0) + shift
        total = sum(w.values())
        st.session_state.ua_weights = {k: v / total for k, v in w.items()}

    st.markdown("##### Channel budget share (%)")
    cols = st.columns(len(PAID_CHANNELS))
    weights = {}
    for col, ch in zip(cols, PAID_CHANNELS):
        with col:
            pct = st.slider(
                ch.replace("_", " ").title(),
                0,
                100,
                int(st.session_state.ua_weights.get(ch, 0) * 100),
                key=f"w_{ch}",
            )
            weights[ch] = pct / 100
    st.session_state.ua_weights = weights

    sim = simulate_reallocation(users, channel, weights, budget)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("New users / month", f"{sim['projected_installs']:,.0f}", f"{sim['incremental_installs']:+,.0f} vs today")
    m2.metric("6-month revenue / month", f"${sim['projected_d180_revenue']:,.0f}", f"${sim['incremental_d180_revenue']:+,.0f}")
    m3.metric("Cost per user", f"${sim['blended_cac']:.2f}", f"{sim['blended_cac'] - sim['baseline_cac']:+.2f}")
    m4.metric("Long-term return", f"{sim['blended_pltv_roas']:.2f}×", help="Predicted 6-month revenue per $1 of acquisition spend")

    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure(
            data=[
                go.Bar(name="Current mix", x=sim["baseline_channels"]["channel"], y=sim["baseline_channels"]["projected_d180_revenue"], marker_color="#64748b"),
                go.Bar(name="Your mix", x=sim["channels"]["channel"], y=sim["channels"]["projected_d180_revenue"], marker_color="#6c5ce7"),
            ]
        )
        fig.update_layout(barmode="group", template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=380, title="6-month revenue by channel ($)")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("**Scenario detail**")
        st.dataframe(
            sim["channels"][["channel", "weight_pct", "spend_usd", "projected_installs", "pltv_roas"]].round(2),
            use_container_width=True,
            hide_index=True,
        )
    st.info("Use this in leadership meetings: agree on a mix here, then validate with Finance on payback timing.")


def tab_executive(channel, users):
    st.subheader("Marketing scorecard")
    st.caption("Last 28 days — the numbers leadership tracks in weekly reviews.")
    render_kpi_row(executive_kpis(channel, users))
    left, right = st.columns(2)
    with left:
        ch_agg = channel.groupby("channel").agg(spend=("spend_usd", "sum"), installs=("installs", "sum")).reset_index()
        fig = px.bar(ch_agg, x="channel", y=["spend", "installs"], barmode="group", color_discrete_sequence=["#6c5ce7", "#00cec9"])
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=380, title="Spend & installs by channel")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        daily = channel.groupby("date")["spend_usd"].sum().reset_index()
        fig2 = px.area(daily, x="date", y="spend_usd", color_discrete_sequence=["#a29bfe"])
        fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=380, title="Daily UA spend")
        st.plotly_chart(fig2, use_container_width=True)


def tab_pltv(users, pltv_result):
    st.subheader("6-month value forecast")
    st.caption("Predicts long-term user revenue from week-one behavior — so you can optimize ads before waiting 6 months.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Typical error", f"${pltv_result.mae:.2f}", help="Lower is better")
    m2.metric("Forecast accuracy", f"{pltv_result.r2:.0%}", help="How closely predictions match actuals on held-out users")
    m3.metric("Method", "Machine learning")
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(pltv_result.feature_importance.head(8), x="importance", y="feature", orientation="h", color_discrete_sequence=["#6c5ce7"])
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=360, title="Feature importance")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        sample = pd.read_csv(MODELS / "pltv_holdout_sample.csv")
        fig2 = px.scatter(sample, x="actual_d180", y="predicted_d180", opacity=0.55, color_discrete_sequence=["#00cec9"])
        fig2.add_trace(go.Scatter(x=[0, sample["actual_d180"].max()], y=[0, sample["actual_d180"].max()], mode="lines", name="Perfect", line=dict(dash="dash", color="#feca57")))
        fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=360, title="Holdout: actual vs predicted D180 LTV")
        st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(channel_pltv_summary(users).round(2), use_container_width=True, hide_index=True)


def tab_mmm():
    st.subheader("Brand + paid marketing impact")
    st.caption("How TikTok/Meta/Google and brand campaigns (TV, influencers) work together to drive installs.")
    mmm = fit_mmm()
    st.metric("In-sample R²", f"{mmm['r2']:.3f}")
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(mmm["coefficients"].head(12), x="coefficient", y="feature", orientation="h", color="coefficient", color_continuous_scale="Purples")
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=420, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.line(mmm["actual_vs_pred"], x="date", y=["actual_installs", "predicted_installs"], color_discrete_sequence=["#00cec9", "#feca57"])
        fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=420, title="Installs: actual vs MMM")
        st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(channel_roi_from_mmm().round(2), use_container_width=True, hide_index=True)


def tab_crm(crm):
    st.subheader("Lifecycle messages")
    st.caption("Email, push, and in-app — ranked by revenue per message sent.")
    summary = crm_channel_summary(crm)
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(summary, x="channel", y="rev_per_send", color="channel", title="Revenue per send")
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", showlegend=False, height=360)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.bar(summary, x="channel", y="open_rate", color="channel", title="Open rate")
        fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", showlegend=False, height=360)
        st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(summary.round(3), use_container_width=True, hide_index=True)


def tab_cohorts():
    st.subheader("User trends")
    st.caption("Retention and revenue maturity by install week and channel.")
    cohort = cohort_retention()
    ch = channel_cohort_ltv()
    fig = px.line(cohort.tail(16), x="cohort_week", y="d7_retention", markers=True, color_discrete_sequence=["#6c5ce7"])
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=340, title="D7 retention by cohort (%)")
    st.plotly_chart(fig, use_container_width=True)
    fig2 = go.Figure()
    for col, color in [("d7_ltv", "#00cec9"), ("d30_ltv", "#6c5ce7"), ("d180_ltv", "#feca57")]:
        fig2.add_trace(go.Bar(name=col, x=ch["attributed_channel"], y=ch[col], marker_color=color))
    fig2.update_layout(barmode="group", template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=380, title="LTV by channel")
    st.plotly_chart(fig2, use_container_width=True)


def tab_etl(validation):
    st.subheader("Data pipeline")
    st.caption("For analysts — how raw ad, install, and CRM feeds become trusted tables.")
    st.markdown("| Stage | What happens |\n|-------|----------------|\n| Ingest | Ad platforms, install tracker, CRM |\n| Validate | Error checks on spend & revenue |\n| Publish | Ready for dashboards & SQL |")
    st.dataframe(validation, use_container_width=True, hide_index=True)
    with st.expander("BigQuery SQL — channel CAC"):
        st.code(
            """SELECT channel, SUM(spend_usd)/SUM(installs) AS cac
FROM `growth_marts.mart_channel_daily`
WHERE date >= DATE_SUB(CURRENT_DATE(), INTERVAL 28 DAY)
GROUP BY 1 ORDER BY cac;""",
            language="sql",
        )


def main():
    inject_styles()
    st.sidebar.markdown("## Atlas Growth Lab")
    st.sidebar.caption("Executive-friendly · sample data")
    st.sidebar.markdown("**Northwind Apps** (demo)")
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        "**Start here:**  \n1. **Ask Atlas** ← copilot  \n2. Budget Playground  \n3. Scorecard"
    )
    with st.sidebar.expander("Metric definitions"):
        for title, desc in METRICS.values():
            st.markdown(f"**{title}** — {desc}")

    if not ensure_data_ready():
        st.error("Run: `python scripts/run_pipeline.py`")
        st.stop()

    try:
        channel, users, crm, validation = load_tables()
        pltv_result = load_pltv()
        story = build_impact_story(users, channel)
    except Exception as exc:
        st.error(f"Failed to load: {exc}")
        st.stop()

    brief_md = executive_summary_markdown(story)
    st.sidebar.download_button(
        "Download executive summary (.md)",
        brief_md,
        file_name="Atlas_Growth_Lab_Executive_Summary.md",
        mime="text/markdown",
        use_container_width=True,
    )
    if (DOCS / "EXECUTIVE_BRIEF.md").exists():
        st.sidebar.download_button(
            "Download full brief (.md)",
            (DOCS / "EXECUTIVE_BRIEF.md").read_text(encoding="utf-8"),
            file_name="EXECUTIVE_BRIEF.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.markdown("## Atlas Growth Lab")
    st.caption("Start with **Ask Atlas** — then explore budget, scorecard, and forecasts.")

    tabs = st.tabs([
        "✨ Ask Atlas",
        "Summary",
        "Budget Playground",
        "Scorecard",
        "Value Forecast",
        "Brand + Paid",
        "Lifecycle",
        "User Trends",
        "Data Pipeline",
    ])
    renders = [
        lambda: tab_copilot(channel, users, story),
        lambda: tab_overview(story, users, channel),
        lambda: tab_ua_simulator(users, channel),
        lambda: tab_executive(channel, users),
        lambda: tab_pltv(users, pltv_result),
        lambda: tab_mmm(),
        lambda: tab_crm(crm),
        lambda: tab_cohorts(),
        lambda: tab_etl(validation),
    ]
    for tab, fn in zip(tabs, renders):
        with tab:
            try:
                fn()
            except Exception as exc:
                st.error(str(exc))

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Shruti Dubal**  \n[GitHub](https://github.com/ShrutiDubal)")


if __name__ == "__main__":
    main()
