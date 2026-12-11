# Demographic Aspect 1a: Household income and data center locations by census tract

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))   # project root, so tract_utils can be imported

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import tract_utils as tu

tu.apply_style()

gj = tu.load_tract_geojson()
centers = tu.load_centers(gj)
inc_all = tu.load_income(gj)

# -- Controls --
st.title("Median Household Income and Data Center Locations by Census Tract")
st.subheader("Is income lower in tracts with more data centers?")
st.write(
    "This map shows the median household income and the number of data centers in each census tract. " 
    "A census tract is a subdivision of a county, and smaller than a zipcode, allowing us to assess the relationship between income and data center locations at a fine-grained level. "
    "Use the controls below to filter data center statuses and toggle the display of individual data center sites."
    )

statuses = st.multiselect(
    "Data center status",
    sorted(centers["status"].dropna().unique()),
    default=[s for s in centers["status"].dropna().unique() if s != "Canceled"],
)
view = st.radio("Map layer", ["Median household income", "Number of data centers"], horizontal=True) 
show_dots = st.checkbox("Show individual data center sites", value=False)

filtered = centers[centers["status"].isin(statuses)]
df = tu.add_dc_metrics(inc_all, filtered)
no_income = df[df["median_income"].isna() | (df["households"] <= 0)]
df = df.drop(no_income.index)

# -- Map --
if view == "Median household income":
    color_col, scale = "median_income", "Greens"
    rng = (float(np.nanpercentile(df["median_income"], 2)), float(np.nanpercentile(df["median_income"], 98)))
else:
    color_col, scale = "data_centers", "Reds"
    rng = (0, max(int(df["data_centers"].max()), 1))

fig = px.choropleth_map(
    df, geojson=gj, locations="tract", color=color_col,
    color_continuous_scale=scale, range_color=rng, hover_name="name",
    hover_data={"tract": False, "median_income": ":$,.0f", "households": ":,", "data_centers": True},
    labels={"median_income": "Median household income", "households": "Households",
            "data_centers": "Data centers"},
    map_style="carto-positron", center={"lat": 37.9, "lon": -78.9}, zoom=6.2, opacity=0.75,
)
if show_dots:
    dots = filtered.dropna(subset=["latitude", "longitude"])
    fig.add_trace(go.Scattermap(
        lat=dots["latitude"], lon=dots["longitude"], mode="markers",
        marker=dict(size=6, color="#1F2A44"),
        text=dots["project_name"] + " (" + dots["status"] + ")",
        hoverinfo="text", name="Data center sites",
    ))
tu.finish_map(fig)   # no tract outlines, Virginia's tracts only
st.plotly_chart(fig, width="stretch")
if view == "Median household income":
    st.caption("Income color scale runs from the 2nd to the 98th percentile so a few extreme tracts don't wash out the map.")

# -- Summary cards: each one says how it compares with Virginia, and how much is behind the number --
st.markdown("### How income compares where data centers are")
st.write(
    "A handful of Northern Virginia tracts hold a large share of the sites and that region is also high-income, so "
    "results can be driven by the top few tracts."
)

grp = tu.groups(df)
va_val = tu.weighted_mean(grp[0][1], "median_income", "households")

cols = st.columns(3)
for c, (label, g) in zip(cols, grp):
    val = tu.weighted_mean(g, "median_income", "households")
    if label.startswith("Virginia"):
        delta, dcolor = "benchmark", "#5B6475"
    else:
        diff, pct = val - va_val, (val - va_val) / va_val * 100
        delta = f"{'▲' if diff >= 0 else '▼'} ${abs(diff):,.0f} ({pct:+.1f}%) vs. Virginia"
        dcolor = "#1F2A44"
    tu.card(c, label, f"${val:,.0f}" if pd.notna(val) else "n/a", delta, dcolor,
            f"{len(g):,} tracts · {int(g['data_centers'].sum()):,} data centers · {int(g['households'].sum()):,} households")

st.markdown("### Key takeaways")

# -- Plain-English readout --
r, rho, p, n = tu.corr_stats(df["median_income"], df["data_centers"]) #calls on the correlation function from tract_utils
some_val = tu.weighted_mean(grp[2][1], "median_income", "households") # weighted mean income for tracts with at least one data center
direction = "higher" if some_val > va_val else "lower"
sig = tu.sig_phrase(p, rho)
st.write(
    f"Tracts with at least one data center have **{direction}** household income than Virginia overall "
    f"(**\\${some_val:,.0f}** vs. **\\${va_val:,.0f}**). Across all {n:,} tracts with income data, the Spearman correlation between "
    f"median income and the number of data centers is **{rho:+.2f}** ({tu.strength(rho)}), {sig}."
)

st.write(
    f"Neighboring tracts are not independent as they are geographically close and may share resources and demographics, " 
        "so the p-value may be inflating the sample size and overstating the significance of the relationship."
)

# -- One chart: where data centers fall across the income range --
q = df.copy()
q["Income quartile"] = pd.qcut(q["median_income"], 4, labels=["Lowest 25%", "Lower-middle", "Upper-middle", "Highest 25%"])
qt = q.groupby("Income quartile", observed=True).agg(
    tracts=("tract", "size"), dcs=("data_centers", "sum"), lo=("median_income", "min"), hi=("median_income", "max")).reset_index()
qt["share"] = qt["dcs"] / qt["dcs"].sum() * 100
qt["lab"] = qt["Income quartile"].astype(str) + "<br>$" + (qt["lo"] / 1000).round().astype(int).astype(str) + "k–$" + (qt["hi"] / 1000).round().astype(int).astype(str) + "k"
bar = go.Figure(go.Bar(
    x=qt["lab"], y=qt["share"], marker_color="#1F2A44",
    text=[f"{s:.0f}%<br>({int(d)} DCs)" for s, d in zip(qt["share"], qt["dcs"])], textposition="outside",
    hovertemplate="%{x}: %{y:.1f}% of data centers<extra></extra>",
))
bar.update_layout(height=340, template="plotly_white", yaxis_title="% of data centers", yaxis_range=[0, max(qt["share"]) * 1.25],
                  title=dict(text="Share of data centers by tract income quartile (each quartile = 25% of tracts)", font=dict(size=14)),
                  margin=dict(l=0, r=0, t=40, b=0), font_family="Source Sans 3")
st.plotly_chart(bar, width="stretch")

st.info(
    "**Graph interpretation:** This shows whether income and data centers move together across tracts, where it appears to be the case, supported by p-value. "
    "However, p-value may be inflated due to the geographic proximity of tracts, so spearman gives the most accurate measure of the relationship, which is that it is not statistically significant enough to say there is a concrete trend."
)

lost = int(filtered.merge(no_income[["tract"]], on="tract")["tract"].count())
st.caption(
    f"**Sources.** Virginia data center inventory, placed in tracts by latitude/longitude"
    f"U.S. Census Bureau, American Community Survey Income in the Last 12 Months (S1901), 2020."
    f"Top-coded values (\\$250,000+) are treated as $250,000. {len(no_income):,} tracts have no usable "
    f"median income (e.g., too few households) and are excluded, along with {lost} selected data centers located in them."
)
