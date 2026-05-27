# Data Dictionary — Atlas Growth Lab

## Raw sources (`data/raw/`)

| File | Grain | Key columns |
|------|-------|-------------|
| `ad_network_daily.csv` | date × channel | spend_usd, reported_installs, impressions, clicks |
| `mmp_installs.csv` | user | user_id, install_date, attributed_channel, geo, platform, d1/d7/d30/d180 metrics |
| `crm_events.csv` | send event | user_id, send_date, crm_channel, opened, converted, revenue_usd |
| `brand_spend_daily.csv` | date × brand_channel | spend_usd (tv, podcast, influencer, display) |

## Processed marts (`data/processed/`)

| Table | Description |
|-------|-------------|
| `mart_channel_daily` | Paid channel spend, installs, CAC, D7 ROAS |
| `mart_users` | User-level attribution + CRM rollup + retention flags |
| `mart_crm_daily` | CRM sends, opens, conversions by channel/day |
| `mart_brand_spend` | Upper-funnel brand spend |
| `etl_validation_log` | Pipeline QA results |

## Model artifacts (`data/models/`)

| File | Description |
|------|-------------|
| `pltv_gb_model.joblib` | Trained Gradient Boosting pLTV model |
| `pltv_feature_importance.csv` | Feature importances |
| `pltv_holdout_sample.csv` | Holdout actual vs predicted sample |

## Core metrics

| Metric | Definition |
|--------|------------|
| CAC | spend_usd / installs |
| D7 ROAS | sum(d7_revenue) / sum(spend) |
| D7 retention | share of users with d7_sessions ≥ 2 |
| pLTV | model-predicted d180_revenue_usd from early signals |
| LTV:CAC | avg(d180_revenue) / CAC |
