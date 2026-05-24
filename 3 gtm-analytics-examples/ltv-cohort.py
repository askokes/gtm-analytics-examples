"""
ltv-cohort.py

Lifetime value by acquisition cohort. Shows how LTV evolves over time and how
it varies by acquisition channel and customer segment.

Input files (CSVs):
  data/customers.csv   — one row per customer with acquisition metadata
  data/revenue.csv     — monthly revenue records per customer

customers.csv columns:
  customer_id       unique identifier
  cohort_month      YYYY-MM (month of first purchase or contract start)
  channel           acquisition channel
  segment           customer segment
  initial_arr       ARR at contract start

revenue.csv columns:
  customer_id       matches customers.csv
  month             YYYY-MM-DD (first day of month)
  mrr               monthly recurring revenue for that month

Output:
  Printed cohort tables
  data/ltv-results.csv
"""

import pandas as pd
import numpy as np
from pathlib import Path


# Gross margin assumption for LTV calculation.
# Update to match your business. SaaS typically 70-85%.
GROSS_MARGIN = 0.75

# Months of history to include in cohort analysis.
# Cohorts with fewer than this many months of data are marked as incomplete.
MIN_COHORT_MONTHS = 6


def load_data():
    customers = pd.read_csv("data/customers.csv")
    revenue = pd.read_csv("data/revenue.csv", parse_dates=["month"])
    customers["cohort_month"] = pd.to_datetime(customers["cohort_month"])
    return customers, revenue


def build_cohort_table(customers: pd.DataFrame, revenue: pd.DataFrame) -> pd.DataFrame:
    """
    Build a cohort retention table showing average cumulative MRR per customer
    at each month since acquisition.
    """
    merged = revenue.merge(customers[["customer_id", "cohort_month"]], on="customer_id")
    merged["months_since_acq"] = (
        (merged["month"].dt.to_period("M") - merged["cohort_month"].dt.to_period("M"))
        .apply(lambda x: x.n)
    )

    cohort_table = (
        merged.groupby(["cohort_month", "months_since_acq"])["mrr"]
        .mean()
        .unstack(fill_value=0)
    )

    # Cumulative revenue per cohort month
    cumulative = cohort_table.cumsum(axis=1)
    return cohort_table, cumulative


def ltv_by_channel(customers: pd.DataFrame, revenue: pd.DataFrame) -> pd.DataFrame:
    """Average cumulative revenue per customer by acquisition channel."""
    merged = revenue.merge(customers[["customer_id", "channel"]], on="customer_id")

    total_revenue = merged.groupby("customer_id")["mrr"].sum().reset_index(name="total_mrr")
    total_revenue = total_revenue.merge(customers[["customer_id", "channel"]], on="customer_id")

    by_channel = total_revenue.groupby("channel").agg(
        customers=("customer_id", "count"),
        avg_ltv=("total_mrr", "mean"),
        median_ltv=("total_mrr", "median"),
        total_revenue=("total_mrr", "sum"),
    ).reset_index()

    by_channel["avg_ltv_with_margin"] = by_channel["avg_ltv"] * GROSS_MARGIN
    return by_channel.sort_values("avg_ltv", ascending=False)


def ltv_by_segment(customers: pd.DataFrame, revenue: pd.DataFrame) -> pd.DataFrame:
    """Average cumulative revenue per customer by segment."""
    merged = revenue.merge(customers[["customer_id", "segment"]], on="customer_id")

    total_revenue = merged.groupby("customer_id")["mrr"].sum().reset_index(name="total_mrr")
    total_revenue = total_revenue.merge(customers[["customer_id", "segment"]], on="customer_id")

    by_segment = total_revenue.groupby("segment").agg(
        customers=("customer_id", "count"),
        avg_ltv=("total_mrr", "mean"),
        median_ltv=("total_mrr", "median"),
    ).reset_index()

    by_segment["avg_ltv_with_margin"] = by_segment["avg_ltv"] * GROSS_MARGIN
    return by_segment.sort_values("avg_ltv", ascending=False)


def cohort_health_flags(cumulative: pd.DataFrame) -> list:
    """Flag cohorts with declining revenue trends."""
    flags = []
    for cohort in cumulative.index:
        row = cumulative.loc[cohort].dropna()
        if len(row) < MIN_COHORT_MONTHS:
            continue
        # Check if the last 3 months of incremental revenue are declining
        incremental = row.diff().dropna()
        if len(incremental) >= 3:
            last_three = incremental.iloc[-3:]
            if (last_three < 0).sum() >= 2:
                flags.append({
                    "cohort": cohort.strftime("%Y-%m"),
                    "flag": "Revenue declining in 2 of last 3 months",
                    "current_cumulative": row.iloc[-1],
                })
    return flags


def print_summary(by_channel: pd.DataFrame, by_segment: pd.DataFrame, flags: list):
    print("\n=== LTV Cohort Analysis ===\n")
    print(f"Gross margin assumption: {GROSS_MARGIN:.0%}")

    print("\n--- LTV by Acquisition Channel ---")
    cols = ["channel", "customers", "avg_ltv", "median_ltv", "avg_ltv_with_margin"]
    print(by_channel[cols].to_string(index=False, float_format="%.0f"))

    print("\n--- LTV by Segment ---")
    cols = ["segment", "customers", "avg_ltv", "median_ltv", "avg_ltv_with_margin"]
    print(by_segment[cols].to_string(index=False, float_format="%.0f"))

    if flags:
        print("\n--- Cohort Health Flags ---")
        for flag in flags:
            print(f"  ! Cohort {flag['cohort']}: {flag['flag']}")
    else:
        print("\nNo cohort health flags.")


def main():
    customers, revenue = load_data()

    cohort_table, cumulative = build_cohort_table(customers, revenue)
    by_channel = ltv_by_channel(customers, revenue)
    by_segment = ltv_by_segment(customers, revenue)
    flags = cohort_health_flags(cumulative)

    print_summary(by_channel, by_segment, flags)

    by_channel.to_csv("data/ltv-results.csv", index=False)
    print("\nResults written to data/ltv-results.csv")


if __name__ == "__main__":
    main()
