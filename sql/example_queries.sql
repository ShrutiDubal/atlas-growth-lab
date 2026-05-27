-- Atlas Growth Lab — example warehouse SQL (BigQuery dialect)
-- Marts mirror data/processed/*.csv for local demo

-- Blended CAC by channel (28-day window)
SELECT
  channel,
  SUM(spend_usd) AS spend_usd,
  SUM(installs) AS installs,
  SAFE_DIVIDE(SUM(spend_usd), SUM(installs)) AS cac,
  SAFE_DIVIDE(SUM(d7_rev), SUM(spend_usd)) AS d7_roas
FROM `northwind_growth.mart_channel_daily`
WHERE date >= DATE_SUB(CURRENT_DATE(), INTERVAL 28 DAY)
GROUP BY channel
ORDER BY spend_usd DESC;

-- Cohort D7 retention by install week
SELECT
  DATE_TRUNC(install_date, WEEK(MONDAY)) AS cohort_week,
  COUNT(*) AS cohort_size,
  AVG(CASE WHEN d7_sessions >= 2 THEN 1 ELSE 0 END) AS d7_retention_rate,
  AVG(d7_revenue_usd) AS avg_d7_ltv,
  AVG(d180_revenue_usd) AS avg_d180_ltv
FROM `northwind_growth.mart_users`
GROUP BY 1
ORDER BY 1 DESC;

-- pLTV scoring features (production would JOIN model output table)
SELECT
  user_id,
  attributed_channel,
  d1_sessions,
  d7_revenue_usd,
  d180_revenue_usd AS actual_d180_ltv
FROM `northwind_growth.mart_users`
WHERE install_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY);

-- CRM lifecycle performance
SELECT
  channel,
  SUM(sends) AS sends,
  SAFE_DIVIDE(SUM(opens), SUM(sends)) AS open_rate,
  SAFE_DIVIDE(SUM(conversions), SUM(opens)) AS open_to_purchase_cvr,
  SUM(revenue_usd) AS crm_attributed_revenue
FROM `northwind_growth.mart_crm_daily`
WHERE date >= DATE_SUB(CURRENT_DATE(), INTERVAL 90 DAY)
GROUP BY channel;