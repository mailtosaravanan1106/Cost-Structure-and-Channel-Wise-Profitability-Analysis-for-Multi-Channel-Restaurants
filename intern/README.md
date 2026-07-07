# SkyCity Auckland Restaurants & Bars — Cost Structure & Channel-Wise Profitability Analysis

Compares net profitability across In-Store, Uber Eats, DoorDash, and Self-Delivery
channels for 1,696 Auckland restaurants, and serves the results through an
interactive Streamlit dashboard with a live commission/delivery-cost simulator.

## Project structure

```
skycity_project/
├── data/
│   ├── skycity_raw.csv           # raw source data (1 row per restaurant)
│   ├── skycity_enriched.csv      # generated: all derived KPIs per restaurant
│   ├── channel_summary.csv       # generated: totals & averages per channel
│   ├── cuisine_summary.csv       # generated: rollup by CuisineType
│   ├── segment_summary.csv       # generated: rollup by Segment
│   └── subregion_summary.csv     # generated: rollup by Subregion
├── 01_analysis.py                # formula validation + KPI derivation + rollups
├── app.py                        # Streamlit dashboard
└── requirements.txt
```

## How to run

```bash
pip install -r requirements.txt

# 1. Rebuild the enriched dataset and summaries (optional — already generated)
python 01_analysis.py

# 2. Launch the dashboard
streamlit run app.py
```

Dashboard opens at `http://localhost:8501` with five pages:
- **Channel Profit Comparison** — net profit/order and margin % across channels, with filters
- **Margin Waterfall** — Revenue → COGS → OPEX → Commission/Delivery Cost → Net Profit, per channel
- **Cost Breakdown** — stacked cost components, Commission Drag Index, Self-Delivery ROI
- **Cuisine & Segment Heatmaps** — margin % by cuisine×channel and segment×channel, plus profit volatility
- **What-If Simulator** — live sliders for commission rate and delivery cost per order, recomputing
  net profit from the documented formulas and showing a self-delivery breakeven check

All filters (cuisine, segment, subregion) in the sidebar apply across every page.

## Formulas used (validated against the provided data, see `01_analysis.py`)

```
InStoreNetProfit       = InStoreRevenue       × (1 − COGSRate − OPEXRate)
UberEatsNetProfit      = UberEatsRevenue      × (1 − COGSRate − OPEXRate − CommissionRate)
DoorDashNetProfit      = DoorDashRevenue      × (1 − COGSRate − OPEXRate − CommissionRate)
SelfDeliveryNetProfit  = SelfDeliveryRevenue  × (1 − COGSRate − OPEXRate) − SD_DeliveryTotalCost
```
All four matched the provided NetProfit columns to within ~$0.005 (floating-point
rounding only) — confirmed before building any KPI on top of them.

## Key derived KPIs

- **Profit per order** — NetProfit ÷ Orders, per channel (the core "true efficiency" metric)
- **Margin %** — NetProfit ÷ Revenue, per channel
- **Commission Drag Index** — commission $ paid ÷ aggregator (Uber Eats + DoorDash) revenue
- **Self-Delivery ROI** — SelfDeliveryNetProfit ÷ SD_DeliveryTotalCost (return per logistics $)
- **Profit Volatility Score** — coefficient of variation of channel margins within each restaurant

## Headline findings

- **Uber Eats carries the highest order volume but by far the lowest profit per order**
  (~$0.32–0.34/order vs. ~$8–12/order for in-store and self-delivery) — a textbook
  case of scaling volume without scaling profit.
- **In-store and self-delivery are the profit engines.** Self-delivery in particular
  converts revenue to profit almost as efficiently as in-store, without the ~28–33%
  commission drag aggregators impose.
- **Full-service restaurants see the weakest self-delivery ROI** relative to other
  segments, suggesting their delivery logistics cost structure doesn't fit their order
  profile as well as QSR or Ghost Kitchen formats do.
- This supports a **margin-aware channel strategy**: use aggregators for reach/discovery,
  but actively shift volume toward self-delivery and in-store where unit economics allow,
  and use the Commission Drag Index as concrete evidence in aggregator negotiations.
