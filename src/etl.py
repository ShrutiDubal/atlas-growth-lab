"""ETL: ingest raw ad/MMP/CRM exports into validated warehouse tables."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.paths import PROCESSED, RAW


@dataclass
class ValidationReport:
    table: str
    row_count: int
    issues: list[str]

    @property
    def passed(self) -> bool:
        return len(self.issues) == 0


def _read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(RAW / name)


def validate_ad_network(df: pd.DataFrame) -> ValidationReport:
    issues = []
    if df["spend_usd"].lt(0).any():
        issues.append("Negative spend detected")
    if df.duplicated(subset=["date", "channel"]).any():
        issues.append("Duplicate date-channel keys")
    null_rate = df["reported_installs"].isna().mean()
    if null_rate > 0.01:
        issues.append(f"High null rate on installs: {null_rate:.1%}")
    return ValidationReport("ad_network_daily", len(df), issues)


def validate_installs(df: pd.DataFrame) -> ValidationReport:
    issues = []
    if df["user_id"].duplicated().any():
        issues.append("Duplicate user_id values")
    if df["d180_revenue_usd"].lt(df["d30_revenue_usd"]).any():
        issues.append("D180 revenue below D30 for some users")
    return ValidationReport("mmp_installs", len(df), issues)


def build_channel_daily(ad: pd.DataFrame, installs: pd.DataFrame) -> pd.DataFrame:
    ad = ad.copy()
    ad["date"] = pd.to_datetime(ad["date"])
    inst = installs.copy()
    inst["install_date"] = pd.to_datetime(inst["install_date"])
    attributed = (
        inst.groupby(["install_date", "attributed_channel"])
        .agg(installs=("user_id", "count"), d7_rev=("d7_revenue_usd", "sum"))
        .reset_index()
        .rename(columns={"install_date": "date", "attributed_channel": "channel"})
    )
    merged = ad.merge(attributed, on=["date", "channel"], how="outer")
    merged["installs"] = merged["installs"].fillna(merged["reported_installs"]).fillna(0)
    merged["spend_usd"] = merged["spend_usd"].fillna(0)
    merged["cac"] = merged["spend_usd"] / merged["installs"].replace(0, pd.NA)
    merged["d7_roas"] = merged["d7_rev"] / merged["spend_usd"].replace(0, pd.NA)
    return merged.sort_values(["date", "channel"])


def build_user_mart(installs: pd.DataFrame, crm: pd.DataFrame) -> pd.DataFrame:
    crm_agg = (
        crm.groupby("user_id")
        .agg(
            crm_sends=("crm_channel", "count"),
            crm_opens=("opened", "sum"),
            crm_conversions=("converted", "sum"),
            crm_revenue_usd=("revenue_usd", "sum"),
        )
        .reset_index()
    )
    mart = installs.merge(crm_agg, on="user_id", how="left").fillna(
        {"crm_sends": 0, "crm_opens": 0, "crm_conversions": 0, "crm_revenue_usd": 0}
    )
    mart["d7_retained"] = mart["d7_retained"].fillna(0).astype(int)
    mart["payback_months"] = mart["d30_revenue_usd"] / (mart["d30_revenue_usd"].mean() / 30 + 1e-6)
    return mart


def build_crm_daily(crm: pd.DataFrame) -> pd.DataFrame:
    crm = crm.copy()
    crm["send_date"] = pd.to_datetime(crm["send_date"])
    daily = (
        crm.groupby(["send_date", "crm_channel"])
        .agg(
            sends=("user_id", "count"),
            opens=("opened", "sum"),
            conversions=("converted", "sum"),
            revenue_usd=("revenue_usd", "sum"),
        )
        .reset_index()
        .rename(columns={"send_date": "date", "crm_channel": "channel"})
    )
    daily["open_rate"] = daily["opens"] / daily["sends"].replace(0, pd.NA)
    daily["cvr"] = daily["conversions"] / daily["opens"].replace(0, pd.NA)
    return daily


def run_etl() -> dict[str, ValidationReport]:
    PROCESSED.mkdir(parents=True, exist_ok=True)

    ad = _read_csv("ad_network_daily.csv")
    installs = _read_csv("mmp_installs.csv")
    crm = _read_csv("crm_events.csv")
    brand = _read_csv("brand_spend_daily.csv")

    reports = [
        validate_ad_network(ad),
        validate_installs(installs),
    ]

    channel_daily = build_channel_daily(ad, installs)
    user_mart = build_user_mart(installs, crm)
    crm_daily = build_crm_daily(crm)

    channel_daily.to_csv(PROCESSED / "mart_channel_daily.csv", index=False)
    user_mart.to_csv(PROCESSED / "mart_users.csv", index=False)
    crm_daily.to_csv(PROCESSED / "mart_crm_daily.csv", index=False)
    brand.to_csv(PROCESSED / "mart_brand_spend.csv", index=False)

    pd.DataFrame([{"table": r.table, "rows": r.row_count, "passed": r.passed, "issues": "; ".join(r.issues)} for r in reports]).to_csv(
        PROCESSED / "etl_validation_log.csv", index=False
    )
    return {r.table: r for r in reports}


if __name__ == "__main__":
    results = run_etl()
    for name, r in results.items():
        status = "PASS" if r.passed else "FAIL"
        print(f"[{status}] {name}: {r.row_count:,} rows — {', '.join(r.issues) or 'ok'}")
