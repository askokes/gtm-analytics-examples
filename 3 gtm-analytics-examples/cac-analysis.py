"""
cac-analysis.py

Customer acquisition cost by channel, segment, and time period.

Input files (CSVs):
  data/spend.csv    — marketing spend by channel and month
  data/deals.csv    — closed-won deals with acquisition channel and segment

spend.csv columns:
  month             YYYY-MM
  channel           channel name (Paid Search, Paid Social, Content, Events, Outbound, etc.)
  spend             dollar amount

deals.csv columns:
  close_date        YYYY-MM-DD
  channel           first-touch or primary acquisition channel
  segment           customer segment (SMB, Mid-Market, Enterprise, etc.)
  arr               annual recurring revenue at close (or deal value)
  sales_cycle_days  days from first touch to close

Output:
  Printed summary tables
  data/cac-results.csv
"""

import pandas as pd
import numpy as np
from pathlib import Path


# --- Column map ---
# Update these if your CSV column names differ.
SPEND_COLS = {
    "month": "month",
    "channel": "channel",
    "spend": "spend",
}

DEALS_COLS = {
    "close_date": "close_date",
    "channel": "channel",
    "segment": "segment",
    "arr": "arr",
    "sales_cycle_days": "sales_cycle_days",
}

# CAC payback threshold in months. Deals with payback > this are flagged.
PAYBACK_WARNING_MONTHS = 18


def load_data():
    spend = pd.read_csv("data/spend.csv", parse_dates=["month"])
    deals = pd.read_csv("data/deals.csv", parse_dates=["close_date"])

    spend = spend.rename(columns={v: k for k, v in SPEND_COLS.items()})
    deals = deals.rename(columns={v: k for k, v in DEALS_COLS.items()})

    deals["month"] = deals["close_date"].dt.to_period("M").dt.to_timestamp()
    return spend, deals


def blended_cac(spend: pd.DataFrame, deals: pd.DataFrame) -> pd.DataFrame:
    """Total spend / total new customers by month."""
    monthly_spend = spend.groupby("month")["spend"].sum().reset_index()
    monthly_deals = deals.groupby("month").size().reset_index(name="new_customers")

    merged = monthly_spend.merge(monthly_deals, on="month", how="outer").fillna(0)
    merged["blended_cac"] = merged.apply(
        lambda r: r["spend"] / r["new_customers"] if r["new_customers"] > 0 else np.nan,
        axis=1
    )
    return merged


def channel_cac(spend: pd.DataFrame, deals: pd.DataFrame) -> pd.DataFrame:
    """Spend and CAC broken down by channel."""
    channel_spend = spend.groupby("channel")["spend"].sum().reset_index()
    channel_deals = deals.groupby("channel").agg(
        new_customers=("channel", "count"),
        total_arr=("arr", "sum"),
        avg_arr=("arr", "mean"),
    ).reset_index()

    merged = channel_spend.merge(channel_deals, on="channel", how="outer").fillna(0)
    merged["cac"] = merged.apply(
        lambda r: r["spend"] / r["new_customers"] if r["new_customers"] > 0 else np.nan,
        axis=1
    )
    merged["ltv_cac_ratio"] = merged.apply(
        lambda r: r["avg_arr"] / r["cac"] if r["cac"] > 0 else np.nan,
        axis=1
    )
    merged["payback_months"] = merged.apply(
        lambda r: r["cac"] / (r["avg_arr"] / 12) if r["avg_arr"] > 0 else np.nan,
        axis=1
    )
    return merged.sort_values("cac")


def segment_cac(spend: pd.DataFrame, deals: pd.DataFrame) -> pd.DataFrame:
    """CAC and deal characteristics by customer segment."""
    # Attribute spend proportionally to segments based on deal mix
    segment_mix = deals.groupby("segment").size() / len(deals)
    total_spend = spend["spend"].sum()

    segment_deals = deals.groupby("segment").agg(
        new_customers=("segment", "count"),
        total_arr=("arr", "sum"),
        avg_arr=("arr", "mean"),
        avg_sales_cycle=("sales_cycle_days", "mean"),
    ).reset_index()

    segment_deals["allocated_spend"] = segment_deals["segment"].map(segment_mix) * total_spend
    segment_deals["cac"] = segment_deals["allocated_spend"] / segment_deals["new_customers"]
    segment_deals["payback_months"] = segment_deals.apply(
        lambda r: r["cac"] / (r["avg_arr"] / 12) if r["avg_arr"] > 0 else np.nan,
        axis=1
    )
    return segment_deals.sort_values("cac")


def print_summary(blended: pd.DataFrame, by_channel: pd.DataFrame, by_segment: pd.DataFrame):
    total_spend = blended["spend"].sum()
    total_customers = blended["new_customers"].sum()
    overall_cac = total_spend / total_customers if total_customers > 0 else 0

    print("\n=== CAC Analysis ===\n")
    print(f"Total spend analyzed:    ${total_spend:>12,.0f}")
    print(f"Total new customers:     {int(total_customers):>12,}")
    print(f"Blended CAC:             ${overall_cac:>12,.0f}")

    print("\n--- CAC by Channel ---")
    cols = ["channel", "spend", "new_customers", "cac", "payback_months", "ltv_cac_ratio"]
    print(by_channel[cols].to_string(index=False, float_format="%.0f"))

    flagged = by_channel[by_channel["payback_months"] > PAYBACK_WARNING_MONTHS]
    if len(flagged) > 0:
        print(f"\n  Channels with payback > {PAYBACK_WARNING_MONTHS} months:")
        for _, row in flagged.iterrows():
            print(f"  ! {row['channel']:20s}  {row['payback_months']:.0f} months payback")

    print("\n--- CAC by Segment ---")
    cols = ["segment", "new_customers", "avg_arr", "cac", "payback_months", "avg_sales_cycle"]
    print(by_segment[cols].to_string(index=False, float_format="%.0f"))


def main():
    spend, deals = load_data()

    blended = blended_cac(spend, deals)
    by_channel = channel_cac(spend, deals)
    by_segment = segment_cac(spend, deals)

    print_summary(blended, by_channel, by_segment)

    results = by_channel[["channel", "spend", "new_customers", "cac", "payback_months", "ltv_cac_ratio"]]
    results.to_csv("data/cac-results.csv", index=False)
    print("\nResults written to data/cac-results.csv")


if __name__ == "__main__":
    main()
