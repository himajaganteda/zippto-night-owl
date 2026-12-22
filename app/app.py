from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
BAND_ORDER = ["00-04 night", "04-07", "07-12", "12-17", "17-22", "22-24"]


@st.cache_data
def load():
    df = pd.read_csv(Path(__file__).parent / "dashboard_orders.csv.gz",
                     parse_dates=["created_ist"])
    df["segment"] = df.is_night.map({True: "Night", False: "Day"})
    df["experiment_group"] = df.experiment_group.fillna("unassigned")
    df["net_gmv"] = df.gmv - df.refund_amt
    return df


df = load()

# ---------- filters ----------
st.sidebar.header("Filters")
all_cities = sorted(df.city_clean.unique())
cities = st.sidebar.multiselect("City", all_cities, default=all_cities)
bands = st.sidebar.multiselect("Hour band", BAND_ORDER, default=BAND_ORDER)
weeks = st.sidebar.slider("Week (week 1 = 3 Aug, launch = week 9)",
                          int(df.week.min()), int(df.week.max()),
                          (int(df.week.min()), int(df.week.max())))
all_groups = sorted(df.experiment_group.unique())
groups = st.sidebar.multiselect("Experiment group", all_groups, default=all_groups)

f = df[df.city_clean.isin(cities) & df.hour_band.isin(bands)
       & df.week.between(*weeks) & df.experiment_group.isin(groups)]

st.title("Zippto Night Owl: night delivery performance")
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------- KPIs ----------
per_cust = f.groupby("customer_id").size()
c = st.columns(6)
c[0].metric("Orders", f"{len(f):,}")
c[1].metric("Net GMV (₹ lakh)", f"{f.net_gmv.sum() / 1e5:,.1f}")
c[2].metric("AOV (₹)", f"{f.gmv.mean():,.1f}")
c[3].metric("Margin / order (₹)", f"{f.contribution_margin.mean():,.1f}")
c[4].metric("Repeat rate", f"{100 * (per_cust >= 2).mean():.1f}%")
c[5].metric("On-time", f"{100 * f.on_time.mean():.1f}%")
st.caption("Margin includes night store cost, spread over each city's night orders since "
           "launch. Repeat rate = customers with 2+ orders in the current filter.")

# ---------- tabs ----------
tab1, tab2 = st.tabs(["Trends", "Drill-down"])

with tab1:
    wk = (f.groupby(["week", "segment"])
           .agg(orders=("order_id", "size"), margin=("contribution_margin", "mean"))
           .reset_index())
    st.plotly_chart(px.line(wk, x="week", y="orders", color="segment",
                            markers=True, title="Orders per week"))
    st.plotly_chart(px.line(wk, x="week", y="margin", color="segment",
                            markers=True, title="Contribution margin per order (₹)"))

with tab2:
    dims = ["city_clean", "hour_band", "week", "experiment_group", "segment"]
    d1 = st.selectbox("Break down by", dims)
    d2 = st.selectbox("Then by (optional)", ["(none)"] + [d for d in dims if d != d1])
    keys = [d1] if d2 == "(none)" else [d1, d2]
    t = (f.groupby(keys)
          .agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
               margin_per_order=("contribution_margin", "mean"),
               on_time_pct=("on_time", lambda s: 100 * s.mean()))
          .round(2).reset_index())
    st.dataframe(t)
    st.plotly_chart(px.bar(t, x=d1, y="margin_per_order",
                           color=None if d2 == "(none)" else d2, barmode="group",
                           title="Margin per order (₹)"))