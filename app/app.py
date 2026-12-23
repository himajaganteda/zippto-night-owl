from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

pio.templates.default = "plotly_dark"
st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")

BAND_ORDER = ["00-04 night", "04-07", "07-12", "12-17", "17-22", "22-24"]
COLORS = {"Night": "#7C83FD", "Day": "#F5A623"}
PALETTE = ["#2A9D8F", "#E76F51", "#E9C46A", "#8AB17D", "#B5838D", "#4EA8DE"]
PACKAGING = 7.0
STORE_COST_PER_NIGHT = 2300.0
# rider cost per order by hour (from cost_rider_by_hour.csv)
RIDER = {**{h: 58.0 for h in range(0, 4)}, 4: 42.0, 5: 42.0,
         **{h: 34.0 for h in range(6, 22)}, 22: 42.0, 23: 42.0}

st.markdown("""
<style>
.banner {background: linear-gradient(135deg,#1B2150,#2D2A6E); border-left: 6px solid #7C83FD;
         padding: 18px 22px; border-radius: 10px; margin-bottom: 18px;}
.banner h3 {margin: 0 0 6px 0; color: #FFFFFF;}
.banner p {margin: 0; color: #D6D9F5; font-size: 1.02rem;}
div[data-testid="stMetric"] {
    background: #151B33; border: 1px solid #2D3566; border-left: 5px solid #7C83FD;
    border-radius: 10px; padding: 14px 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.35);}
div[data-testid="stMetricLabel"] p {color: #AEB4E8 !important; font-size: 0.95rem;}
div[data-testid="stMetricValue"] {color: #FFFFFF !important; font-size: 1.9rem;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load():
    df = pd.read_csv(Path(__file__).parent / "dashboard_orders.csv.gz",
                     parse_dates=["created_ist"])
    df["segment"] = df.is_night.map({True: "Night", False: "Day"})
    df["experiment_group"] = df.experiment_group.fillna("unassigned")
    df["net_gmv"] = df.gmv - df.refund_amt
    df["rider_cost"] = df.hour_ist.map(RIDER)
    df["packaging"] = PACKAGING
    df["store_cost"] = (df.net_rev - df.rider_cost - df.packaging
                        - df.contribution_margin).clip(lower=0)
    return df


df = load()

# ---------- headline (always uses all data since launch) ----------
night = df[df.is_night & df.since_launch]
day = df[~df.is_night & df.since_launch]
n_margin = night.contribution_margin.mean()
d_margin = day.contribution_margin.mean()
pre_store = (night.net_rev - night.rider_cost - night.packaging).mean()
store_nights = night.store_cost.sum() / STORE_COST_PER_NIGHT
per_store_night = len(night) / store_nights
breakeven = STORE_COST_PER_NIGHT / pre_store
verb = "lose" if n_margin < 0 else "earn"

st.title("🦉 Zippto Night Owl")
st.markdown(
    f"""<div class="banner"><h3>Night orders {verb} ₹{abs(n_margin):.2f} each;
    day orders earn ₹{d_margin:.2f}.</h3>
    <p>Each night order earns ₹{pre_store:.2f} before the fixed night-store cost.
    A store-night needs about <b>{breakeven:.0f} orders</b> to break even, but stores
    average <b>{per_store_night:.0f}</b>. (Whole dataset since launch, not affected by filters.)</p></div>""",
    unsafe_allow_html=True)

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

if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------- KPIs ----------
per_cust = f.groupby("customer_id").size()
r1 = st.columns(3)
r2 = st.columns(3)
r1[0].metric("Orders", f"{len(f):,}")
r1[1].metric("Net GMV (₹ lakh)", f"{f.net_gmv.sum() / 1e5:,.1f}")
r1[2].metric("AOV (₹)", f"{f.gmv.mean():,.1f}")
r2[0].metric("Margin / order (₹)", f"{f.contribution_margin.mean():,.1f}")
r2[1].metric("Repeat rate", f"{100 * (per_cust >= 2).mean():.1f}%")
r2[2].metric("On-time", f"{100 * f.on_time.mean():.1f}%")
st.caption("Margin includes night store cost, spread over each city's night orders since "
           "launch. Repeat rate = customers with 2+ orders in the current filter.")

tab1, tab2, tab3 = st.tabs(["Overview", "Unit economics", "Drill-down"])

# ---------- Overview ----------
with tab1:
    wk = (f.groupby(["week", "segment"])
           .agg(orders=("order_id", "size"), margin=("contribution_margin", "mean"))
           .reset_index())
    a, b = st.columns(2)
    a.plotly_chart(px.line(wk, x="week", y="orders", color="segment", markers=True,
                           color_discrete_map=COLORS, title="Orders per week"))
    b.plotly_chart(px.line(wk, x="week", y="margin", color="segment", markers=True,
                           color_discrete_map=COLORS,
                           title="Contribution margin per order (₹)"))


# ---------- Unit economics ----------
def waterfall(d, title, color):
    parts = [("Net revenue", d.net_rev.mean()), ("Rider cost", -d.rider_cost.mean()),
             ("Packaging", -d.packaging.mean()), ("Night store cost", -d.store_cost.mean())]
    total = sum(v for _, v in parts)
    fig = go.Figure(go.Waterfall(
        x=[n for n, _ in parts] + ["Margin / order"],
        measure=["relative"] * 4 + ["total"],
        y=[v for _, v in parts] + [total],
        text=[f"{v:+.1f}" for _, v in parts] + [f"{total:.1f}"],
        textposition="outside",
        increasing={"marker": {"color": "#2A9D8F"}},
        decreasing={"marker": {"color": "#E76F51"}},
        totals={"marker": {"color": color}}))
    fig.update_layout(title=title, showlegend=False, yaxis_title="₹ per order")
    return fig


with tab2:
    st.subheader("Where does each order's money go? (₹ per order, current filters)")
    cols2 = st.columns(2)
    for col, seg in zip(cols2, ["Night", "Day"]):
        d = f[f.segment == seg]
        if d.empty:
            col.info(f"No {seg.lower()} orders in the current filters.")
        else:
            col.plotly_chart(waterfall(d, f"{seg} orders ({len(d):,})", COLORS[seg]))

    st.subheader("Margin per order by city and hour band")
    pv = f.pivot_table(index="city_clean", columns="hour_band",
                       values="contribution_margin", aggfunc="mean")
    pv = pv[[b for b in BAND_ORDER if b in pv.columns]]
    st.plotly_chart(px.imshow(pv, text_auto=".0f", aspect="auto",
                              color_continuous_scale="RdYlGn",
                              color_continuous_midpoint=0,
                              labels={"color": "₹ / order"}))
    st.caption("The 00-04 night band includes the fixed night-store cost; other bands have none.")

# ---------- Drill-down ----------
with tab3:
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
    if d2 == "(none)":
        t["result"] = t.margin_per_order.apply(lambda v: "Profit" if v >= 0 else "Loss")
        fig = px.bar(t, x=d1, y="margin_per_order", color="result",
                     color_discrete_map={"Profit": "#2A9D8F", "Loss": "#E76F51"},
                     title="Margin per order (₹)")
    else:
        fig = px.bar(t, x=d1, y="margin_per_order", color=d2, barmode="group",
                     color_discrete_sequence=PALETTE, title="Margin per order (₹)")
    st.plotly_chart(fig)