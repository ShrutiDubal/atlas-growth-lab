"""CRM / lifecycle campaign analytics."""

from __future__ import annotations

import pandas as pd


def crm_channel_summary(crm_daily: pd.DataFrame) -> pd.DataFrame:
    agg = (
        crm_daily.groupby("channel")
        .agg(sends=("sends", "sum"), opens=("opens", "sum"), conversions=("conversions", "sum"), revenue=("revenue_usd", "sum"))
        .reset_index()
    )
    agg["open_rate"] = agg["opens"] / agg["sends"].replace(0, pd.NA)
    agg["rev_per_send"] = agg["revenue"] / agg["sends"].replace(0, pd.NA)
    agg["cvr_open_to_purchase"] = agg["conversions"] / agg["opens"].replace(0, pd.NA)
    return agg.sort_values("rev_per_send", ascending=False)
