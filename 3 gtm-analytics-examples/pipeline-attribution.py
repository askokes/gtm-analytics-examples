"""
pipeline-attribution.py

Marketing-sourced and marketing-influenced pipeline by channel and campaign.
Runs three attribution models side by side: first-touch, last-touch, and linear.

Input files (CSVs):
  data/touches.csv   — marketing touchpoints per deal (one row per touch)
  data/deals.csv     — closed-won deals with ARR

touches.csv columns:
  deal_id           matches deals.csv
  touch_date        YYYY-MM-DD
  channel           marketing channel
  campaign          campaign name (optional)
  touch_type        first / middle / last (optional; derived if not provided)

deals.csv columns:
  deal_id           unique identifier
  close_date        YYYY-MM-DD
  arr               deal value
  segment           customer segment (optional)
  sales_cycle_days  days from first touch to close (optional)

Output:
  Printed attribution tables showing all three models
  data/attribution-results.csv
"""

import pandas as pd
import numpy as np


def load_data():
    touches = pd.read_csv("data/touches.csv", parse_dates=["touch_date"])
    deals = pd.read_csv("data/deals.csv", parse_dates=["close_date"])
    return touches, deals


def assign_touch_types(touches: pd.DataFrame) -> pd.DataFrame:
    """Mark each touch as first, last, or middle per deal."""
    touches = touches.sort_values(["deal_id", "touch_date"])

    touch_types = []
    for deal_id, group in touches.groupby("deal_id"):
        n = len(group)
        for i, (idx, _) in enumerate(group.iterrows()):
            if n == 1:
                touch_types.append((idx, "first"))
            elif i == 0:
                touch_types.append((idx, "first"))
            elif i == n - 1:
                touch_types.append((idx, "last"))
            else:
                touch_types.append((idx, "middle"))

    type_map = {idx: t for idx, t in touch_types}
    touches["touch_type"] = touches.index.map(type_map)
    return touches


def first_touch_attribution(touches: pd.DataFrame, deals: pd.DataFrame) -> pd.DataFrame:
    """100% credit to the first marketing touch."""
    first_touches = touches[touches["touch_type"] == "first"][["deal_id", "channel", "campaign"]]
    merged = first_touches.merge(deals[["deal_id", "arr"]], on="deal_id")

    return (
        merged.groupby("channel")
        .agg(deals=("deal_id", "count"), attributed_arr=("arr", "sum"))
        .reset_index()
        .sort_values("attributed_arr", ascending=False)
    )


def last_touch_attribution(touches: pd.DataFrame, deals: pd.DataFrame) -> pd.DataFrame:
    """100% credit to the last marketing touch."""
    last_touches = touches[touches["touch_type"] == "last"][["deal_id", "channel", "campaign"]]
    merged = last_touches.merge(deals[["deal_id", "arr"]], on="deal_id")

    return (
        merged.groupby("channel")
        .agg(deals=("deal_id", "count"), attributed_arr=("arr", "sum"))
        .reset_index()
        .sort_values("attributed_arr", ascending=False)
    )


def linear_attribution(touches: pd.DataFrame, deals: pd.DataFrame) -> pd.DataFrame:
    """Equal credit distributed across all touches for a deal."""
    touch_counts = touches.groupby("deal_id").size().reset_index(name="n_touches")
    touches_with_counts = touches.merge(touch_counts, on="deal_id")
    touches_with_arr = touches_with_counts.merge(deals[["deal_id", "arr"]], on="deal_id")
    touches_with_arr["attributed_arr"] = touches_with_arr["arr"] / touches_with_arr["n_touches"]

    return (
        touches_with_arr.groupby("channel")
        .agg(
            weighted_deals=("deal_id", lambda x: len(x) / touch_counts.set_index("deal_id").loc[x, "n_touches"].mean()),
            attributed_arr=("attributed_arr", "sum"),
        )
        .reset_index()
        .sort_values("attributed_arr", ascending=False)
    )


def comparison_table(first: pd.DataFrame, last: pd.DataFrame, linear: pd.DataFrame) -> pd.DataFrame:
    """Merge all three models into a single comparison table."""
    first = first.rename(columns={"attributed_arr": "first_touch_arr", "deals": "first_touch_deals"})
    last = last.rename(columns={"attributed_arr": "last_touch_arr", "deals": "last_touch_deals"})
    linear = linear.rename(columns={"attributed_arr": "linear_arr"})

    merged = first.merge(last[["channel", "last_touch_arr"]], on="channel", how="outer")
    merged = merged.merge(linear[["channel", "linear_arr"]], on="channel", how="outer")
    merged = merged.fillna(0)

    # Flag channels where first-touch and last-touch attribution diverge significantly
    merged["model_divergence"] = (
        (merged["first_touch_arr"] - merged["last_touch_arr"]).abs() /
        merged[["first_touch_arr", "last_touch_arr"]].max(axis=1).replace(0, np.nan)
    )

    return merged.sort_values("linear_arr", ascending=False)


def print_summary(first: pd.DataFrame, last: pd.DataFrame, linear: pd.DataFrame, comparison: pd.DataFrame, deals: pd.DataFrame):
    total_arr = deals["arr"].sum()
    total_deals = len(deals)

    print("\n=== Pipeline Attribution Analysis ===\n")
    print(f"Total pipeline analyzed:  ${total_arr:>12,.0f}")
    print(f"Total deals:              {total_deals:>12,}")

    print("\n--- First-Touch Attribution ---")
    print("Full credit to the channel that generated initial awareness.")
    print(first[["channel", "deals", "attributed_arr"]].to_string(index=False, float_format="%.0f"))

    print("\n--- Last-Touch Attribution ---")
    print("Full credit to the channel that closed the loop before the sale.")
    print(last[["channel", "deals", "attributed_arr"]].to_string(index=False, float_format="%.0f"))

    print("\n--- Linear Attribution ---")
    print("Equal credit distributed across all touches.")
    print(linear[["channel", "attributed_arr"]].to_string(index=False, float_format="%.0f"))

    print("\n--- Model Comparison ---")
    cols = ["channel", "first_touch_arr", "last_touch_arr", "linear_arr", "model_divergence"]
    print(comparison[cols].to_string(index=False, float_format="%.0f"))

    high_divergence = comparison[comparison["model_divergence"] > 0.4]
    if len(high_divergence) > 0:
        print("\n  Channels with high model divergence (>40% gap between first and last touch):")
        for _, row in high_divergence.iterrows():
            print(f"  ! {row['channel']:20s}  First: ${row['first_touch_arr']:>10,.0f}  Last: ${row['last_touch_arr']:>10,.0f}")
        print("  These channels look very different depending on how you measure them.")
        print("  Worth investigating the buyer journey in more detail.")


def main():
    touches, deals = load_data()

    if "touch_type" not in touches.columns:
        touches = assign_touch_types(touches)

    first = first_touch_attribution(touches, deals)
    last = last_touch_attribution(touches, deals)
    linear = linear_attribution(touches, deals)
    comparison = comparison_table(first, last, linear)

    print_summary(first, last, linear, comparison, deals)

    comparison.to_csv("data/attribution-results.csv", index=False)
    print("\nResults written to data/attribution-results.csv")


if __name__ == "__main__":
    main()
