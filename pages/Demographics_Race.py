# Layer 01b: Is racial composition related to where Virginia's data centers are located? (census-tract level)
# Demographic Aspect (Aquila)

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
race = tu.load_race(gj)

# -- Controls --
st.title("Race and Data Center Locations by Census Tract")
st.subheader("Do Virginia's data centers sit in tracts with a different racial makeup than the state overall?")
st.write(
    "This map shows the racial composition of residents in each census tract. "
    "A census tract is a subdivision of a county, and smaller than a zipcode, allowing us to assess the relationship between racial composition and data center locations at a fine-grained level."
    )
st.write(
    " Use the controls below to filter data center statuses and toggle by race."
    "\n Updates will be reflected in the map and the table directly below, along with an explanation of the findings."
)

group = st.selectbox("Race shown on the map", [tu.MINORITY_LABEL] + list(tu.RACE_GROUPS.keys()))
# c1, c2 = st.columns([3, 2])
statuses = st.multiselect(
    "Data center status",
    sorted(centers["status"].dropna().unique()),
    default=[s for s in centers["status"].dropna().unique() if s != "Canceled"],
)
show_dots = st.checkbox("Show individual data center sites", value=False)

filtered = centers[centers["status"].isin(statuses)]
df = tu.add_dc_metrics(race, filtered)
df["share"] = df[group] / df["population"] * 100

# -- Map --
vmax = float(np.nanpercentile(df["share"], 98))
fig = px.choropleth_map(
    df, geojson=gj, locations="tract", color="share",
    color_continuous_scale="Blues", range_color=(0, max(vmax, 1)),
    hover_name="name",
    hover_data={"tract": False, "share": ":.1f", "population": ":,", "data_centers": True},
    labels={"share": "Share of residents (%)", "population": "Population", "data_centers": "Data centers"},
    map_style="carto-positron", center={"lat": 37.9, "lon": -78.9}, zoom=6.2, opacity=0.75,
)
if show_dots:
    dots = filtered.dropna(subset=["latitude", "longitude"])
    fig.add_trace(go.Scattermap(
        lat=dots["latitude"], lon=dots["longitude"], mode="markers",
        marker=dict(size=6, color="#C0392B"),
        text=dots["project_name"] + " (" + dots["status"] + ")",
        hoverinfo="text", name="Data center sites",
    ))
fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=600, font_family="Source Sans 3")
st.plotly_chart(fig, width="stretch")
st.caption(f"Color scale is capped at the 98th percentile ({vmax:.0f}%) so a few extreme tracts don't wash out the map.")

# -- Findings: one table + one plain-English readout --
short = group.split(" (")[0]
rows = []
for label, g in tu.groups(df):
    rows.append({"Tracts": label, "Count": len(g), "Data centers": int(g["data_centers"].sum()),
                 f"{short} share of residents (%)": tu.weighted_mean(g, "share", "population")})
tbl = pd.DataFrame(rows)
col = f"{short} share of residents (%)"

st.markdown(f"### {short}: tracts with data centers vs. the rest of Virginia")
st.dataframe(tbl, hide_index=True, width="stretch", column_config={col: st.column_config.NumberColumn(format="%.1f")})

va, none_, some = tbl.loc[0, col], tbl.loc[1, col], tbl.loc[2, col]
r, rho, p, n = tu.corr_stats(df["share"], df["data_centers"])
gap = some - none_
sig = tu.sig_phrase(p, rho)
st.write(
    f"In tracts with at least one data center, **{some:.1f}%** of residents {tu.RACE_PHRASE[group]}, versus **{none_:.1f}%** in tracts "
    f"with none (a gap of **{gap:+.1f} points**) and **{va:.1f}%** statewide. Across all {n:,} tracts the Spearman correlation "
    f"between this share and the number of data centers is **{rho:+.2f}**, which is **{tu.strength(rho)}**, {sig}."
)

with st.expander("See every race / ethnicity group"):
    out = []
    for g in [tu.MINORITY_LABEL] + list(tu.RACE_GROUPS):
        s = df[g] / df["population"] * 100
        d2 = df.assign(_s=s)
        _, rho_g, p_g, _ = tu.corr_stats(s, d2["data_centers"])
        out.append({
            "Group": g,
            "Virginia (%)": tu.weighted_mean(d2, "_s", "population"),
            "Tracts with data centers (%)": tu.weighted_mean(d2[d2["data_centers"] >= 1], "_s", "population"),
            "Tracts without (%)": tu.weighted_mean(d2[d2["data_centers"] == 0], "_s", "population"),
            "Spearman ρ": rho_g, "p-value": p_g,
        })
    st.dataframe(pd.DataFrame(out), hide_index=True, width="stretch", column_config={
        c: st.column_config.NumberColumn(format="%.1f") for c in ["Virginia (%)", "Tracts with data centers (%)", "Tracts without (%)"]
    } | {"Spearman ρ": st.column_config.NumberColumn(format="%.2f"), "p-value": st.column_config.NumberColumn(format="%.3f")})

st.info(
    "**Table Chart Interpretation:** Overall, most tracts have zero data centers, so Spearman (rank-based)"
    " is more reliable than Pearson which tends to overestimate the correlation in such fine-grained data."
    " The Spearman correlation for all the races is <= 0.1, indicating a weak relationship."
    " Thus, it appears that the racial/ethnic composition of a tract has little influence on the presence of data centers."
)

matched = int(filtered["tract"].notna().sum())
st.caption(
    f"**Sources.** Virginia data center inventory, placed in tracts by latitude/longitude\n"
    f"U.S. Census Bureau, 2020 Decennial Census (DHC, table P9), census tracts. Hispanic or Latino residents are counted as Hispanic \n"
    f"regardless of race; all other groups are non-Hispanic. 'All minority groups combined' = everyone except non-Hispanic White alone. \n "
    f"Shares for groups of tracts are weighted by population. "
    f"Tracts with zero population are excluded. "
)
