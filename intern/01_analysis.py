"""
SkyCity Auckland Restaurants & Bars
Cost Structure & Channel-Wise Profitability Analysis

Validates the provided net-profit formulas, then derives all channel-level
KPIs: per-order profit, margin %, commission drag, self-delivery ROI, and
profit volatility -- at the restaurant level and rolled up by cuisine/segment.
"""
import numpy as np
import pandas as pd

RAW_PATH = "data/skycity_raw.csv"

CHANNELS = ["InStore", "UberEats", "DoorDash", "SelfDelivery"]


def load_raw():
    return pd.read_csv(RAW_PATH)


def validate_profit_formulas(df: pd.DataFrame):
    """Sanity-check the provided NetProfit columns against the documented formulas.
    Returns max absolute discrepancy per channel (should be ~0, i.e. rounding only)."""
    checks = {}
    calc_instore = df["InStoreRevenue"] * (1 - df["COGSRate"] - df["OPEXRate"])
    checks["InStore"] = (calc_instore - df["InStoreNetProfit"]).abs().max()

    calc_ue = df["UberEatsRevenue"] * (1 - df["COGSRate"] - df["OPEXRate"] - df["CommissionRate"])
    checks["UberEats"] = (calc_ue - df["UberEatsNetProfit"]).abs().max()

    calc_dd = df["DoorDashRevenue"] * (1 - df["COGSRate"] - df["OPEXRate"] - df["CommissionRate"])
    checks["DoorDash"] = (calc_dd - df["DoorDashNetProfit"]).abs().max()

    calc_sd = df["SelfDeliveryRevenue"] * (1 - df["COGSRate"] - df["OPEXRate"]) - df["SD_DeliveryTotalCost"]
    checks["SelfDelivery"] = (calc_sd - df["SelfDeliveryNetProfit"]).abs().max()

    return checks


def add_derived_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # ---- Per-order profit (net profit / orders on that channel) ----
    for ch, orders_col in zip(CHANNELS,
                               ["InStoreOrders", "UberEatsOrders", "DoorDashOrders", "SelfDeliveryOrders"]):
        profit_col = f"{ch}NetProfit"
        df[f"{ch}_ProfitPerOrder"] = np.where(
            df[orders_col] > 0, df[profit_col] / df[orders_col], np.nan
        )

    # ---- Margin % per channel (net profit / revenue) ----
    for ch, rev_col in zip(CHANNELS,
                           ["InStoreRevenue", "UberEatsRevenue", "DoorDashRevenue", "SelfDeliveryRevenue"]):
        profit_col = f"{ch}NetProfit"
        df[f"{ch}_Margin"] = np.where(
            df[rev_col] > 0, df[profit_col] / df[rev_col], np.nan
        )

    # ---- Commission drag ($ lost to aggregator commissions) ----
    df["UberEats_CommissionDrag"] = df["UberEatsRevenue"] * df["CommissionRate"]
    df["DoorDash_CommissionDrag"] = df["DoorDashRevenue"] * df["CommissionRate"]
    df["Total_CommissionDrag"] = df["UberEats_CommissionDrag"] + df["DoorDash_CommissionDrag"]

    # Commission Drag Index = commission $ lost as a share of the commissioned channels' revenue
    aggregator_revenue = df["UberEatsRevenue"] + df["DoorDashRevenue"]
    df["CommissionDragIndex"] = np.where(
        aggregator_revenue > 0, df["Total_CommissionDrag"] / aggregator_revenue, np.nan
    )

    # ---- Self-Delivery ROI = net profit generated per $ spent on delivery logistics ----
    df["SelfDeliveryROI"] = np.where(
        df["SD_DeliveryTotalCost"] > 0,
        df["SelfDeliveryNetProfit"] / df["SD_DeliveryTotalCost"],
        np.nan,
    )

    # ---- Cost component decomposition ($ terms, per channel) ----
    df["InStore_COGS$"] = df["InStoreRevenue"] * df["COGSRate"]
    df["InStore_OPEX$"] = df["InStoreRevenue"] * df["OPEXRate"]

    df["UberEats_COGS$"] = df["UberEatsRevenue"] * df["COGSRate"]
    df["UberEats_OPEX$"] = df["UberEatsRevenue"] * df["OPEXRate"]

    df["DoorDash_COGS$"] = df["DoorDashRevenue"] * df["COGSRate"]
    df["DoorDash_OPEX$"] = df["DoorDashRevenue"] * df["OPEXRate"]

    df["SelfDelivery_COGS$"] = df["SelfDeliveryRevenue"] * df["COGSRate"]
    df["SelfDelivery_OPEX$"] = df["SelfDeliveryRevenue"] * df["OPEXRate"]
    df["SelfDelivery_DeliveryCost$"] = df["SD_DeliveryTotalCost"]

    # ---- Totals across all channels ----
    df["TotalRevenue"] = (df["InStoreRevenue"] + df["UberEatsRevenue"]
                           + df["DoorDashRevenue"] + df["SelfDeliveryRevenue"])
    df["TotalNetProfit"] = (df["InStoreNetProfit"] + df["UberEatsNetProfit"]
                             + df["DoorDashNetProfit"] + df["SelfDeliveryNetProfit"])
    df["OverallMargin"] = np.where(df["TotalRevenue"] > 0, df["TotalNetProfit"] / df["TotalRevenue"], np.nan)

    # ---- Profit Volatility Score: coefficient of variation of channel margins, per restaurant ----
    margin_cols = [f"{ch}_Margin" for ch in CHANNELS]
    df["ProfitVolatilityScore"] = df[margin_cols].std(axis=1) / df[margin_cols].mean(axis=1).abs()

    return df


def channel_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    orders_cols = {"InStore": "InStoreOrders", "UberEats": "UberEatsOrders",
                   "DoorDash": "DoorDashOrders", "SelfDelivery": "SelfDeliveryOrders"}
    rev_cols = {"InStore": "InStoreRevenue", "UberEats": "UberEatsRevenue",
                "DoorDash": "DoorDashRevenue", "SelfDelivery": "SelfDeliveryRevenue"}
    for ch in CHANNELS:
        total_orders = df[orders_cols[ch]].sum()
        total_revenue = df[rev_cols[ch]].sum()
        total_profit = df[f"{ch}NetProfit"].sum()
        rows.append({
            "Channel": ch,
            "TotalOrders": int(total_orders),
            "TotalRevenue": round(total_revenue, 2),
            "TotalNetProfit": round(total_profit, 2),
            "AvgMargin%": round(df[f"{ch}_Margin"].mean() * 100, 2),
            "AvgProfitPerOrder": round(df[f"{ch}_ProfitPerOrder"].mean(), 2),
            "OverallProfitPerOrder": round(total_profit / total_orders, 2) if total_orders else np.nan,
        })
    return pd.DataFrame(rows)


def cuisine_segment_summary(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    agg_dict = {}
    for ch in CHANNELS:
        agg_dict[f"{ch}_AvgMargin%"] = (f"{ch}_Margin", lambda s: s.mean() * 100)
        agg_dict[f"{ch}_AvgProfitPerOrder"] = (f"{ch}_ProfitPerOrder", "mean")

    grouped = df.groupby(group_col)
    out = grouped.agg(
        NumRestaurants=("RestaurantID", "count"),
        TotalRevenue=("TotalRevenue", "sum"),
        TotalNetProfit=("TotalNetProfit", "sum"),
        OverallMargin=("OverallMargin", "mean"),
        AvgCommissionDragIndex=("CommissionDragIndex", "mean"),
        AvgSelfDeliveryROI=("SelfDeliveryROI", "mean"),
        AvgProfitVolatility=("ProfitVolatilityScore", "mean"),
    ).reset_index()

    for ch in CHANNELS:
        out[f"{ch}_AvgMargin%"] = grouped[f"{ch}_Margin"].mean().values * 100
        out[f"{ch}_AvgProfitPerOrder"] = grouped[f"{ch}_ProfitPerOrder"].mean().values

    return out


def main():
    df = load_raw()

    checks = validate_profit_formulas(df)
    print("Formula validation (max abs discrepancy, should be ~$0.005 rounding only):")
    for ch, diff in checks.items():
        print(f"  {ch}: {diff:.6f}")

    enriched = add_derived_metrics(df)
    enriched.to_csv("data/skycity_enriched.csv", index=False)

    ch_summary = channel_summary(enriched)
    ch_summary.to_csv("data/channel_summary.csv", index=False)
    print("\nChannel summary:\n", ch_summary)

    cuisine_summary = cuisine_segment_summary(enriched, "CuisineType")
    cuisine_summary.to_csv("data/cuisine_summary.csv", index=False)

    segment_summary = cuisine_segment_summary(enriched, "Segment")
    segment_summary.to_csv("data/segment_summary.csv", index=False)

    subregion_summary = cuisine_segment_summary(enriched, "Subregion")
    subregion_summary.to_csv("data/subregion_summary.csv", index=False)

    print("\nSaved: skycity_enriched.csv, channel_summary.csv, cuisine_summary.csv, "
          "segment_summary.csv, subregion_summary.csv")


if __name__ == "__main__":
    main()
