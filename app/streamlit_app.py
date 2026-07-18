from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


DATA = Path(__file__).resolve().parents[1] / "data" / "sample" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    path = DATA / f"{name}.csv"
    if not path.exists():
        st.error("Sample marts are missing. Run: python -m commercepulse.pipeline --profile sample")
        st.stop()
    return pd.read_csv(path)


st.set_page_config(page_title="CommercePulse 360", page_icon="◉", layout="wide")
st.markdown("""<style>
.stApp{background:#f6f5f1;color:#173f3a}.block-container{padding-top:2rem}.metric-card{background:white;border-radius:16px;padding:18px;box-shadow:0 8px 30px rgba(23,63,58,.06)}
[data-testid="stSidebar"]{background:#183b37}[data-testid="stSidebar"] *{color:white}.stTabs [data-baseweb="tab-list"]{gap:8px}
</style>""", unsafe_allow_html=True)

st.sidebar.markdown("## CommercePulse 360")
st.sidebar.caption("Luma Home Market · synthetic portfolio data")
page = st.sidebar.radio("Navigate", ["Executive Overview", "Customer Analytics", "Funnel & Digital", "Campaign Performance", "Product & Inventory", "Experimentation Lab"])

kpis = load("executive_kpis").iloc[0]

if page == "Executive Overview":
    st.caption("01 · EXECUTIVE OVERVIEW")
    st.title("Commercial performance in one view")
    cols = st.columns(4)
    metrics = [
        ("Net revenue", f"US$ {kpis['net_revenue']/1_000_000:.1f}M"),
        ("Gross margin", f"{kpis['gross_margin_pct']:.1%}"),
        ("Orders", f"{kpis['orders']:,.0f}"),
        ("Average order value", f"US$ {kpis['average_order_value']:,.0f}"),
        ("Conversion", f"{kpis['conversion_rate']:.1%}"),
        ("Repeat purchase", f"{kpis['repeat_purchase_rate']:.1%}"),
        ("Return rate", f"{kpis['return_rate']:.1%}"),
        ("ROAS", f"{kpis['roas']:.2f}x"),
    ]
    for index, (label, value) in enumerate(metrics):
        cols[index % 4].metric(label, value)
    campaign = load("campaign_performance").head(10)
    product = load("product_performance").head(12)
    left, right = st.columns([1.15, .85])
    left.plotly_chart(px.bar(campaign, x="campaign_name", y="margin_after_ad_spend", color="roas", title="Campaign margin after media spend", color_continuous_scale="Teal"), use_container_width=True)
    right.plotly_chart(px.scatter(product, x="revenue", y="margin_pct", size="units", hover_name="product_name", title="Product revenue vs. margin"), use_container_width=True)
    st.info("Executive signal: prioritize profitable growth—revenue alone is not the decision metric.")

elif page == "Customer Analytics":
    st.caption("02 · CUSTOMER ANALYTICS")
    st.title("Retention and explainable segments")
    cohorts = load("cohorts")
    segments = load("customer_segments")
    pivot = cohorts.loc[cohorts["period_number"] <= 12].pivot_table(index="cohort", columns="period_number", values="retention_rate", aggfunc="mean")
    st.plotly_chart(px.imshow(pivot, color_continuous_scale="Teal", aspect="auto", labels={"x":"Months since first purchase", "y":"Cohort", "color":"Retention"}, title="Monthly customer retention"), use_container_width=True)
    col1, col2 = st.columns([.8, 1.2])
    segment_counts = segments.groupby("segment", as_index=False).agg(customers=("customer_id", "nunique"), revenue=("monetary", "sum"))
    col1.plotly_chart(px.bar(segment_counts.sort_values("customers"), x="customers", y="segment", orientation="h", title="Customer segments"), use_container_width=True)
    selected = col2.selectbox("Inspect a segment", sorted(segments["segment"].unique()))
    col2.dataframe(segments.loc[segments["segment"].eq(selected), ["customer_id", "country", "frequency", "monetary", "margin", "recency_days", "digital_activity"]].head(100), use_container_width=True, hide_index=True)

elif page == "Funnel & Digital":
    st.caption("03 · FUNNEL & DIGITAL ANALYTICS")
    st.title("Where digital intent is lost")
    funnel = load("funnel")
    fig = go.Figure(go.Funnel(y=funnel["stage"].str.replace("_", " ").str.title(), x=funnel["sessions"], textinfo="value+percent initial"))
    fig.update_layout(title="Configurable commerce funnel")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(funnel.style.format({"step_conversion":"{:.1%}", "dropoff":"{:.1%}", "overall_conversion":"{:.1%}"}), use_container_width=True, hide_index=True)
    st.warning("Events with missing session keys and technical duplicates are quarantined, not silently deleted.")

elif page == "Campaign Performance":
    st.caption("04 · CAMPAIGN PERFORMANCE")
    st.title("Investment, revenue and profitable growth")
    campaigns = load("campaign_performance")
    source = st.multiselect("Source", sorted(campaigns["source"].unique()), default=sorted(campaigns["source"].unique()))
    filtered = campaigns.loc[campaigns["source"].isin(source)]
    st.plotly_chart(px.scatter(filtered, x="spend", y="revenue", size="customers", color="margin_after_ad_spend", hover_name="campaign_name", title="Campaign economics", color_continuous_scale="RdYlGn"), use_container_width=True)
    st.dataframe(filtered[["campaign_name", "source", "objective", "spend", "revenue", "roas", "cac", "margin_after_ad_spend"]].style.format({"spend":"${:,.0f}", "revenue":"${:,.0f}", "roas":"{:.2f}x", "cac":"${:,.0f}", "margin_after_ad_spend":"${:,.0f}"}), use_container_width=True, hide_index=True)

elif page == "Product & Inventory":
    st.caption("05 · PRODUCT & INVENTORY")
    st.title("Demand, margin and availability")
    products = load("product_performance")
    inventory = load("inventory_performance")
    merged = products.merge(inventory[["product_id", "stockout_rate", "days_of_inventory"]], on="product_id", how="left")
    category = st.selectbox("Category", ["All", *sorted(merged["category_name"].unique())])
    if category != "All": merged = merged.loc[merged["category_name"].eq(category)]
    left, right = st.columns(2)
    left.plotly_chart(px.scatter(merged, x="revenue", y="margin_pct", size="units", color="stockout_rate", hover_name="product_name", title="Sales, margin and stockout risk"), use_container_width=True)
    right.plotly_chart(px.bar(merged.nlargest(12, "stockout_rate"), x="stockout_rate", y="product_name", orientation="h", title="Highest stockout rates"), use_container_width=True)
    st.dataframe(merged.head(150), use_container_width=True, hide_index=True)

else:
    st.caption("06 · EXPERIMENTATION LAB")
    st.title("Evidence before rollout")
    experiments = load("experiment_results")
    selected_name = st.selectbox("Experiment", experiments["experiment_name"].tolist())
    row = experiments.loc[experiments["experiment_name"].eq(selected_name)].iloc[0]
    cols = st.columns(4)
    cols[0].metric("Absolute lift", f"{row['absolute_lift']:.2%}")
    cols[1].metric("Relative lift", f"{row['relative_lift']:.1%}")
    cols[2].metric("p-value", f"{row['p_value']:.4f}")
    cols[3].metric("SRM p-value", f"{row['srm_p_value']:.4f}")
    st.markdown(f"**95% confidence interval:** {row['ci_low']:.2%} to {row['ci_high']:.2%}")
    st.success(row["recommendation"])
    st.caption("A p-value below 0.05 is not sufficient: commercial relevance, guardrails, SRM and limitations are evaluated together.")

