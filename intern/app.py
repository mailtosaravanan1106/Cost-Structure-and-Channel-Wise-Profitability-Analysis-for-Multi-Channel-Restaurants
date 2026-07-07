"""
SkyCity Auckland Restaurants & Bars
Cost Structure & Channel-Wise Profitability Analysis - Streamlit Dashboard
"""
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="SkyCity Auckland | Channel Profitability", layout="wide", page_icon="🍽️")

CHANNELS = ["InStore", "UberEats", "DoorDash", "SelfDelivery"]
CHANNEL_COLORS = {"InStore": "#2E86AB", "UberEats": "#06C167", "DoorDash": "#E9302E", "SelfDelivery": "#F4A300"}


@st.cache_data
def load_data():
    df = pd.read_csv("data/skycity_enriched.csv")
    channel_summary = pd.read_csv("data/channel_summary.csv")
    cuisine_summary = pd.read_csv("data/cuisine_summary.csv")
    segment_summary = pd.read_csv("data/segment_summary.csv")
    subregion_summary = pd.read_csv("data/subregion_summary.csv")
    return df, channel_summary, cuisine_summary, segment_summary, subregion_summary


df, channel_summary, cuisine_summary, segment_summary, subregion_summary = load_data()

CUISINES = sorted(df["CuisineType"].unique())
SEGMENTS = sorted(df["Segment"].unique())
SUBREGIONS = sorted(df["Subregion"].unique())


def recompute_whatif(sub_df, commission_rate, delivery_cost_per_order):
    """Recompute net profit for UberEats/DoorDash/SelfDelivery under new commission
    rate / delivery cost assumptions, using the documented formulas, holding
    COGS/OPEX rates and revenue/order counts fixed."""
    d = sub_df.copy()
    d["UberEatsNetProfit_wi"] = d["UberEatsRevenue"] * (1 - d["COGSRate"] - d["OPEXRate"] - commission_rate)
    d["DoorDashNetProfit_wi"] = d["DoorDashRevenue"] * (1 - d["COGSRate"] - d["OPEXRate"] - commission_rate)
    d["SD_DeliveryTotalCost_wi"] = delivery_cost_per_order * d["SelfDeliveryOrders"]
    d["SelfDeliveryNetProfit_wi"] = (
        d["SelfDeliveryRevenue"] * (1 - d["COGSRate"] - d["OPEXRate"]) - d["SD_DeliveryTotalCost_wi"]
    )
    d["InStoreNetProfit_wi"] = d["InStoreNetProfit"]  # unaffected
    return d


# ---------------------------------------------------------------- Sidebar
st.sidebar.title("🍽️ SkyCity Auckland")
page = st.sidebar.radio(
    "Navigate",
    ["Channel Profit Comparison", "Margin Waterfall", "Cost Breakdown", "Cuisine & Segment Heatmaps", "What-If Simulator"],
)
st.sidebar.markdown("---")
st.sidebar.markdown("**Filters**")
sel_cuisine = st.sidebar.multiselect("Cuisine Type", CUISINES, default=CUISINES)
sel_segment = st.sidebar.multiselect("Segment", SEGMENTS, default=SEGMENTS)
sel_subregion = st.sidebar.multiselect("Subregion", SUBREGIONS, default=SUBREGIONS)

filtered = df[
    df["CuisineType"].isin(sel_cuisine) & df["Segment"].isin(sel_segment) & df["Subregion"].isin(sel_subregion)
]
st.sidebar.caption(f"{len(filtered):,} of {len(df):,} restaurants match current filters.")

# ================================================================== PAGE 1
if page == "Channel Profit Comparison":
    st.title("📊 Channel-Wise Profit Comparison")
    st.write(
        "High order volume does not guarantee profitability — this page compares "
        "**net profit per order** and **margin %** across all four channels."
    )

    orders_cols = {"InStore": "InStoreOrders", "UberEats": "UberEatsOrders",
                   "DoorDash": "DoorDashOrders", "SelfDelivery": "SelfDeliveryOrders"}
    rev_cols = {"InStore": "InStoreRevenue", "UberEats": "UberEatsRevenue",
                "DoorDash": "DoorDashRevenue", "SelfDelivery": "SelfDeliveryRevenue"}

    rows = []
    for ch in CHANNELS:
        total_orders = filtered[orders_cols[ch]].sum()
        total_profit = filtered[f"{ch}NetProfit"].sum()
        total_rev = filtered[rev_cols[ch]].sum()
        rows.append({
            "Channel": ch,
            "TotalOrders": total_orders,
            "TotalRevenue": total_rev,
            "TotalNetProfit": total_profit,
            "ProfitPerOrder": total_profit / total_orders if total_orders else 0,
            "Margin%": (total_profit / total_rev * 100) if total_rev else 0,
        })
    live_summary = pd.DataFrame(rows)

    c1, c2, c3, c4 = st.columns(4)
    for col, ch in zip([c1, c2, c3, c4], CHANNELS):
        r = live_summary[live_summary.Channel == ch].iloc[0]
        col.metric(ch, f"${r['ProfitPerOrder']:.2f} /order", f"{r['Margin%']:.1f}% margin")

    colA, colB = st.columns(2)
    with colA:
        fig = px.bar(live_summary, x="Channel", y="ProfitPerOrder", color="Channel",
                     color_discrete_map=CHANNEL_COLORS,
                     labels={"ProfitPerOrder": "Net Profit per Order ($)"},
                     title="Net profit per order by channel")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with colB:
        fig = px.bar(live_summary, x="Channel", y="Margin%", color="Channel",
                     color_discrete_map=CHANNEL_COLORS,
                     labels={"Margin%": "Margin (%)"},
                     title="Margin % by channel")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Volume vs. profitability — the core tension")
    fig2 = px.scatter(
        live_summary, x="TotalOrders", y="ProfitPerOrder", size="TotalRevenue", color="Channel",
        color_discrete_map=CHANNEL_COLORS, text="Channel",
        labels={"TotalOrders": "Total Orders", "ProfitPerOrder": "Net Profit per Order ($)"},
    )
    fig2.update_traces(textposition="top center")
    st.plotly_chart(fig2, use_container_width=True)
    st.info(
        "Uber Eats carries the highest order volume but the lowest profit per order — "
        "the classic 'volume without margin' trap. In-store and self-delivery generate "
        "far more profit per order despite lower volume."
    )

# ================================================================== PAGE 2
elif page == "Margin Waterfall":
    st.title("💧 Margin Waterfall — Revenue to Net Profit")
    channel_pick = st.selectbox("Channel", CHANNELS)

    rev_col = {"InStore": "InStoreRevenue", "UberEats": "UberEatsRevenue",
               "DoorDash": "DoorDashRevenue", "SelfDelivery": "SelfDeliveryRevenue"}[channel_pick]
    revenue = filtered[rev_col].sum()
    cogs = filtered[f"{channel_pick}_COGS$"].sum() if channel_pick != "InStore" else filtered["InStore_COGS$"].sum()
    opex = filtered[f"{channel_pick}_OPEX$"].sum() if channel_pick != "InStore" else filtered["InStore_OPEX$"].sum()

    if channel_pick in ["UberEats", "DoorDash"]:
        commission = filtered[f"{channel_pick}_CommissionDrag"].sum()
        net = revenue - cogs - opex - commission
        measures = ["absolute", "relative", "relative", "relative", "total"]
        x = ["Gross Revenue", "− COGS", "− OPEX", "− Commission", "Net Profit"]
        y = [revenue, -cogs, -opex, -commission, net]
    elif channel_pick == "SelfDelivery":
        delivery_cost = filtered["SelfDelivery_DeliveryCost$"].sum()
        net = revenue - cogs - opex - delivery_cost
        measures = ["absolute", "relative", "relative", "relative", "total"]
        x = ["Gross Revenue", "− COGS", "− OPEX", "− Delivery Cost", "Net Profit"]
        y = [revenue, -cogs, -opex, -delivery_cost, net]
    else:
        net = revenue - cogs - opex
        measures = ["absolute", "relative", "relative", "total"]
        x = ["Gross Revenue", "− COGS", "− OPEX", "Net Profit"]
        y = [revenue, -cogs, -opex, net]

    fig = go.Figure(go.Waterfall(
        x=x, y=y, measure=measures,
        decreasing={"marker": {"color": "#E9302E"}},
        increasing={"marker": {"color": "#2E86AB"}},
        totals={"marker": {"color": "#F4A300"}},
    ))
    fig.update_layout(title=f"{channel_pick}: Revenue → Net Profit waterfall", yaxis_title="$")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### All channels side by side")
    fig2 = go.Figure()
    for ch in CHANNELS:
        rc = {"InStore": "InStoreRevenue", "UberEats": "UberEatsRevenue",
              "DoorDash": "DoorDashRevenue", "SelfDelivery": "SelfDeliveryRevenue"}[ch]
        rv = filtered[rc].sum()
        np_ = filtered[f"{ch}NetProfit"].sum()
        fig2.add_trace(go.Bar(name=ch, x=["Revenue", "Net Profit"], y=[rv, np_],
                               marker_color=CHANNEL_COLORS[ch]))
    fig2.update_layout(barmode="group", title="Revenue vs. Net Profit — all channels")
    st.plotly_chart(fig2, use_container_width=True)

# ================================================================== PAGE 3
elif page == "Cost Breakdown":
    st.title("🧾 Cost Component Breakdown")

    cost_rows = []
    for ch in CHANNELS:
        rc = {"InStore": "InStoreRevenue", "UberEats": "UberEatsRevenue",
              "DoorDash": "DoorDashRevenue", "SelfDelivery": "SelfDeliveryRevenue"}[ch]
        revenue = filtered[rc].sum()
        cogs = filtered[f"{ch}_COGS$"].sum()
        opex = filtered[f"{ch}_OPEX$"].sum()
        commission = filtered[f"{ch}_CommissionDrag"].sum() if ch in ["UberEats", "DoorDash"] else 0
        delivery = filtered["SelfDelivery_DeliveryCost$"].sum() if ch == "SelfDelivery" else 0
        cost_rows += [
            {"Channel": ch, "Component": "COGS", "Amount": cogs},
            {"Channel": ch, "Component": "OPEX", "Amount": opex},
        ]
        if commission:
            cost_rows.append({"Channel": ch, "Component": "Commission", "Amount": commission})
        if delivery:
            cost_rows.append({"Channel": ch, "Component": "Delivery Logistics", "Amount": delivery})

    cost_df = pd.DataFrame(cost_rows)
    fig = px.bar(cost_df, x="Channel", y="Amount", color="Component", barmode="stack",
                 title="Cost components by channel ($)",
                 color_discrete_map={"COGS": "#8E9AAF", "OPEX": "#CBC0D3", "Commission": "#E9302E",
                                      "Delivery Logistics": "#F4A300"})
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Commission Drag Index by channel (aggregators only)")
    drag_summary = filtered.groupby("CuisineType").agg(
        AvgCommissionDragIndex=("CommissionDragIndex", "mean"),
        AvgSelfDeliveryROI=("SelfDeliveryROI", "mean"),
    ).reset_index()
    fig2 = px.bar(drag_summary.sort_values("AvgCommissionDragIndex", ascending=False),
                  x="CuisineType", y="AvgCommissionDragIndex",
                  title="Commission Drag Index by cuisine (share of aggregator revenue lost to commission)",
                  labels={"AvgCommissionDragIndex": "Commission Drag Index"})
    st.plotly_chart(fig2, use_container_width=True)

    st.markdown("#### Self-Delivery ROI by cuisine")
    fig3 = px.bar(drag_summary.sort_values("AvgSelfDeliveryROI", ascending=False),
                  x="CuisineType", y="AvgSelfDeliveryROI",
                  title="Self-Delivery ROI (net profit per $ spent on delivery logistics)",
                  labels={"AvgSelfDeliveryROI": "Self-Delivery ROI"})
    st.plotly_chart(fig3, use_container_width=True)

# ================================================================== PAGE 4
elif page == "Cuisine & Segment Heatmaps":
    st.title("🔥 Cuisine & Segment Profitability Heatmaps")

    tab1, tab2 = st.tabs(["By Cuisine Type", "By Segment"])

    margin_cols = [f"{ch}_Margin" for ch in CHANNELS]

    with tab1:
        pivot = filtered.groupby("CuisineType")[margin_cols].mean() * 100
        pivot.columns = CHANNELS
        fig = px.imshow(pivot, text_auto=".1f", aspect="auto", color_continuous_scale="RdYlGn",
                         labels=dict(x="Channel", y="Cuisine", color="Margin %"),
                         title="Average margin % by cuisine × channel")
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        pivot2 = filtered.groupby("Segment")[margin_cols].mean() * 100
        pivot2.columns = CHANNELS
        fig2 = px.imshow(pivot2, text_auto=".1f", aspect="auto", color_continuous_scale="RdYlGn",
                          labels=dict(x="Channel", y="Segment", color="Margin %"),
                          title="Average margin % by segment × channel")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("#### Profit volatility by cuisine")
    vol = filtered.groupby("CuisineType")["ProfitVolatilityScore"].mean().sort_values(ascending=False)
    fig3 = px.bar(vol, labels={"value": "Profit Volatility Score", "CuisineType": "Cuisine"},
                  title="Margin volatility across channels (higher = less consistent channel mix profitability)")
    st.plotly_chart(fig3, use_container_width=True)

# ================================================================== PAGE 5
elif page == "What-If Simulator":
    st.title("🎛️ Commission & Delivery Cost What-If Simulator")
    st.write(
        "Adjust the aggregator commission rate and self-delivery cost per order to see "
        "how channel-level net profit responds — holding revenue, order counts, COGS, "
        "and OPEX fixed at current filtered values."
    )

    col1, col2 = st.columns(2)
    with col1:
        new_commission = st.slider("Aggregator Commission Rate", 0.15, 0.40,
                                    float(filtered["CommissionRate"].mean()), step=0.01)
    with col2:
        new_delivery_cost = st.slider("Self-Delivery Cost per Order ($)", 0.5, 8.0,
                                       float(filtered["DeliveryCostPerOrder"].mean()), step=0.1)

    wi = recompute_whatif(filtered, new_commission, new_delivery_cost)

    current_totals = {
        "InStore": filtered["InStoreNetProfit"].sum(),
        "UberEats": filtered["UberEatsNetProfit"].sum(),
        "DoorDash": filtered["DoorDashNetProfit"].sum(),
        "SelfDelivery": filtered["SelfDeliveryNetProfit"].sum(),
    }
    whatif_totals = {
        "InStore": wi["InStoreNetProfit_wi"].sum(),
        "UberEats": wi["UberEatsNetProfit_wi"].sum(),
        "DoorDash": wi["DoorDashNetProfit_wi"].sum(),
        "SelfDelivery": wi["SelfDeliveryNetProfit_wi"].sum(),
    }

    cols = st.columns(4)
    for c, ch in zip(cols, CHANNELS):
        delta = whatif_totals[ch] - current_totals[ch]
        c.metric(f"{ch} Net Profit", f"${whatif_totals[ch]:,.0f}", f"{delta:+,.0f}")

    compare_df = pd.DataFrame({
        "Channel": CHANNELS,
        "Current": [current_totals[ch] for ch in CHANNELS],
        "What-If": [whatif_totals[ch] for ch in CHANNELS],
    }).melt(id_vars="Channel", var_name="Scenario", value_name="NetProfit")

    fig = px.bar(compare_df, x="Channel", y="NetProfit", color="Scenario", barmode="group",
                 title="Current vs. what-if net profit by channel")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Self-delivery breakeven check")
    breakeven_cost = (filtered["SelfDeliveryRevenue"] * (1 - filtered["COGSRate"] - filtered["OPEXRate"])).sum() / \
        filtered["SelfDeliveryOrders"].sum()
    st.write(
        f"At current filtered scale, self-delivery breaks even (net profit = $0) at a "
        f"delivery cost of **${breakeven_cost:.2f} per order**. Your slider is set to "
        f"**${new_delivery_cost:.2f}**, leaving "
        f"**${breakeven_cost - new_delivery_cost:.2f}** of margin cushion per order."
        if new_delivery_cost < breakeven_cost else
        f"⚠️ At **${new_delivery_cost:.2f}** per order, self-delivery cost exceeds the "
        f"breakeven point of **${breakeven_cost:.2f}** — this channel would be loss-making "
        f"at current order volumes."
    )
