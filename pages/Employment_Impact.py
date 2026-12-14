import pandas as pd
import geopandas as gpd
import streamlit as st
import plotly.express as px
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "raw_data"
st.set_page_config(
    page_title="The Economics of Data Center Expansion",
    layout="wide"
)

BLUE = "#356A99"
RED = "#B83A3A"
WHITE = "#FFFFFF"
GRAY = "#A8B3BF"


st.markdown("""
<style>

.stApp {
    background-color: #FFFFFF;
    color: #202124;
}

[data-testid="stMainBlockContainer"] {
    max-width: 1200px;
    padding-top: 2.5rem;
}

h1, h2, h3 {
    color: #202124;
    letter-spacing: -0.025em;
}

[data-testid="stMetricValue"] {
    color: #356A99;
}

</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():

    employment = pd.read_csv(
        DATA_DIR / "employment_master.csv",
        dtype={"FIPS": str}
    )

    growth = pd.read_csv(
        DATA_DIR / "employment_growth_results.csv",
        dtype={"FIPS": str}
    )

    centers = pd.read_csv(
        DATA_DIR / "cleanview_with_fips.csv",
        dtype={"FIPS": str}
    )

    counties = gpd.read_file(
        DATA_DIR / "cb_2025_us_county_500k.shp"
    )
    # Keep Virginia only
    counties = counties[
        counties["STATEFP"] == "51"
    ].copy()

    counties = counties[
        ["GEOID", "NAMELSAD", "geometry"]
    ]

    counties = counties.rename(columns={
        "GEOID": "FIPS",
        "NAMELSAD": "County"
    })

    counties = counties.to_crs(epsg=4326)

    return employment, growth, centers, counties


employment, growth, centers, counties = load_data()


# Get county names
county_names = counties[
    ["FIPS", "County"]
].drop_duplicates("FIPS")

# Add county names to our employment results
growth = growth.merge(
    county_names,
    on="FIPS",
    how="left"
)

growth["County"] = growth["County"].fillna(
    growth["FIPS"]
)

# Calculate additional data centers
growth["Additional facilities"] = (
    growth["data_center_count_2026"]
    - growth["data_center_count_2022"]
)

# Identify positive and negative growth
growth["Growth sign"] = growth[
    "employment_growth"
].apply(
    lambda x: "Growth" if x >= 0 else "Decline"
)

# Convert geographic boundaries to GeoJSON
geojson = counties.__geo_interface__


# Net change in quarterly average workplace employment
# Use the existing employment data rather than loading another file.
growth["Net employment change"] = (
    growth["employment_2026"] - growth["employment_2022"]
)

# Shorter labels for the charts
labels = {
    "employment_growth": "Employment growth (%)",
    "Additional facilities": "Additional recorded facilities",
    "data_center_count_2022": "Facilities in 2022",
    "data_center_count_2026": "Facilities in 2026",
    "Net employment change": "Net employment change",
    "County": ""
}

st.title("The Economics of Data Center Expansion")
st.write("""
Do Virginia communities with data centers experience greater employment
 growth? We compare facility expansion and workplace employment, then
 investigate whether the relationship holds beyond the largest hubs.
""")
col1, col2, col3 = st.columns(3)
col1.metric("Geographic areas", growth["FIPS"].nunique())
col2.metric("Matched facility records", len(centers))
col3.metric("Quarterly employment observations", len(employment))
st.caption("Sources: Cleanview, BLS QCEW, and U.S. Census county boundaries were used to analyze employment growth. " \
"The Cleanview dataset may not capture all data centers, " \
"as the available CSV may not reflect the most recent facility openings or updates.")

st.divider()

# 01 — Geography and the largest expansions
st.header("Where is data center expansion occurring?")
st.write("Compare recorded facility expansion with employment growth. Both measures appear when you hover over a county.")
column = "employment_growth"
color_scale = [RED, WHITE, BLUE]
limit = max(1, growth[column].abs().max())
color_range = [-limit, limit]
map_caption = "Red = employment decline; blue = employment growth."

fig = px.choropleth(
    growth, geojson=geojson, locations="FIPS",
    featureidkey="properties.FIPS", color=column,
    color_continuous_scale=color_scale, range_color=color_range,
    hover_name="County", labels=labels,
hover_data={
    "Additional facilities": ":.0f",
    "employment_growth": ":.2f",
    "Net employment change": ":,.0f",
    "data_center_count_2026": ":.0f",
    "FIPS": False
})
map_caption = (
    " In this map, red indicates where there was a employment decline overall from 2022 to 2026. As well as, blue shows where there was a employment growth"
    " overall from 2022 to 2026 across all industries."
)
fig.update_geos(fitbounds="locations", visible=False, bgcolor=WHITE)
fig.update_traces(marker_line_width=0.6, marker_line_color=GRAY)
fig.update_layout(height=440, paper_bgcolor=WHITE, margin=dict(l=0,r=0,t=10,b=0))
st.plotly_chart(fig, use_container_width=True, key="virginia_heatmap")
st.caption(map_caption)

st.subheader("Five largest recorded expansions")
top_counties = growth.sort_values("Additional facilities", ascending=False).head(5)
table = top_counties[["County", "data_center_count_2022", "data_center_count_2026", "Additional facilities", "Net employment change", "employment_growth"]].copy()
table = table.rename(columns=labels)
table = table.rename(columns={"": "County"})
st.dataframe(table, hide_index=True, use_container_width=True, column_config={
    "Employment growth (%)": st.column_config.NumberColumn(format="%.2f%%"),
    "Net employment change": st.column_config.NumberColumn(format="%.0f")
})
st.write("Although these five geographic areas experienced the largest increase in recorded data center facilities, their employment trends do not establish that data center expansion caused employment growth. Other factors, such as existing industries, population growth, and broader economic development, may have contributed." \
" To better understand this relationship, we next compare areas based on their data center development history.")
st.divider()

# 02 — Compare groups
st.header("Do data center communities grow faster?")
summary = growth.groupby("group").agg(
    average_growth=("employment_growth", "mean"),
    median_growth=("employment_growth", "median"),
    areas=("FIPS", "count")
).reset_index()
group_order = ["Established data center areas", "New data center areas", "No recorded operating centers"]
st.caption("Established: recorded centers by 2022. New: first recorded centers after 2022 through 2026. Neither: zero in both years.")
statistic = st.radio("Compare using", ["Average", "Median"], horizontal=True)
if statistic == "Average":
    measure = "average_growth"
else:
    measure = "median_growth"
fig = px.bar(summary, x=measure, y="group", orientation="h", color="group",
    color_discrete_map={group_order[0]: BLUE, group_order[1]: "#80ABC9", group_order[2]: GRAY},
    category_orders={"group": group_order}, hover_data=["areas"], text=measure,
    labels={measure: f"{statistic} employment growth (%)", "group": "", "areas": "Geographic areas"})
fig.update_traces(texttemplate="%{x:.2f}%", textposition="outside", cliponaxis=False)
fig.update_yaxes(autorange="reversed")
fig.update_layout(template="plotly_white", showlegend=False, height=300, margin=dict(l=10,r=55,t=10,b=10))
st.plotly_chart(fig, use_container_width=True, key="group_comparison")
established = summary.loc[summary["group"] == group_order[0], measure].iloc[0]
without = summary.loc[summary["group"] == group_order[2], measure].iloc[0]
st.write(f"Established areas had {statistic.lower()} employment growth of **{established:.2f}%**, versus **{without:.2f}%** in areas without recorded operating centers. This comparison does not control for pre-existing economic differences.")
st.caption("Each geographic area receives equal weight. Employment growth covers all covered industries.")
st.divider()

# 03 — Test the relationship and sensitivity to major hubs
st.header("Does data center expansion drive employment growth?")
st.write("Does adding more facilities correspond to faster employment growth, or is the relationship driven by a few major hubs?")
dc_areas = growth[growth["data_center_count_2026"] > 0].copy()
without_hubs = growth[~growth["FIPS"].isin(["51107", "51153"])].copy()
corr_columns = ["Additional facilities", "employment_growth"]
all_corr = growth[corr_columns].corr().iloc[0,1]
dc_corr = dc_areas[corr_columns].corr().iloc[0,1]
no_hubs_corr = without_hubs[corr_columns].corr().iloc[0,1]
col1, col2, col3 = st.columns(3)
col1.metric("Statewide correlation", f"{all_corr:.2f}")
col2.metric("Data center areas only", f"{dc_corr:.2f}")
col3.metric("Statewide without two hubs", f"{no_hubs_corr:.2f}")
st.caption("Pearson correlation ranges from −1 to +1; a value near zero indicates little linear association.")
scope = st.radio("Explore the relationship", ["All Virginia areas", "Data center areas only", "All areas without Loudoun and Prince William"], horizontal=True)
if scope == "Data center areas only":
    selected_data = dc_areas.copy()
elif scope == "All areas without Loudoun and Prince William":
    selected_data = without_hubs.copy()
else:
    selected_data = growth.copy()
selected_data["Label"] = selected_data["County"].where(selected_data["FIPS"].isin(["51107", "51153", "51117", "51087"]), "")
fig = px.scatter(selected_data, x="Additional facilities", y="employment_growth", hover_name="County", color="Growth sign", text="Label", color_discrete_map={"Growth": BLUE, "Decline": RED}, labels=labels, hover_data=["data_center_count_2022", "data_center_count_2026", "Net employment change"])
fig.update_traces(marker=dict(size=9, opacity=0.8), textposition="top center")
fig.add_hline(y=0, line_dash="dot", line_color=GRAY)
fig.update_layout(template="plotly_white", height=420, legend_title_text="", margin=dict(t=35,r=40))
st.plotly_chart(fig, use_container_width=True, key="employment_correlation")
st.caption(f"Selected sample: {len(selected_data)} geographic areas; correlation: {selected_data[corr_columns].corr().iloc[0,1]:.2f}.")
st.write(f"The statewide correlation changes from **{all_corr:.2f}** to **{no_hubs_corr:.2f}** when Loudoun and Prince William are excluded. Facility counts alone cannot establish that data centers caused employment growth.")
st.divider()

# 04 — Compare two communities using the existing data
st.header("Why do similar expansions have different outcomes?")
st.write("Compare two communities by facility expansion, percentage employment growth and net employment change. The default comparison is Mecklenburg and Henrico.")
county_options = growth["County"].dropna().sort_values().unique().tolist()
left, right = st.columns(2)
with left:
    county_a = st.selectbox("First geographic area", county_options, index=county_options.index("Mecklenburg County"), key="county_a")
with right:
    county_b = st.selectbox("Second geographic area", county_options, index=county_options.index("Henrico County"), key="county_b")
comparison = growth[growth["County"].isin([county_a, county_b])].copy()
for name, panel in [(county_a, left), (county_b, right)]:
    result = growth[growth["County"] == name].iloc[0]
    with panel:
        st.metric("Additional recorded facilities", int(result["Additional facilities"]))
        st.metric("Employment growth", f"{result['employment_growth']:.2f}%")
        st.metric("Net employment change", f"{result['Net employment change']:+,.0f}")
        st.caption(f"Recorded facilities in 2026: {int(result['data_center_count_2026'])}")
        if result["data_center_count_2026"] == 0:
            st.caption("Zero means no currently operating records with known opening years in this historical count, not necessarily no facilities.")
history = employment.merge(comparison[["FIPS", "County"]], on="FIPS", how="inner")
history = history.sort_values(["year", "qtr"])
history["Quarter"] = history["year"].astype(str) + " Q" + history["qtr"].astype(str)
# Index employment to the first quarter so differently sized economies can be compared.
history["Employment index"] = history["employment"] / history.groupby("FIPS")["employment"].transform("first") * 100

# Create the graph
fig = px.line(
    history,
    x="Quarter",
    y="Employment index",
    color="County",
    markers=True
)

# Simplify the x-axis
fig.update_xaxes(
    tickmode="array",
    tickvals=["2022 Q1", "2023 Q1", "2024 Q1",
              "2025 Q1", "2026 Q1"],
    ticktext=["2022", "2023", "2024", "2025", "2026"],
    tickangle=0,
    title_text="Year"
)

fig.update_yaxes(
    title_text="Employment Index (2022 = 100)"
)

# Display the graph
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "This graph is not limited to Data Centers jobs only"
)
# 05 — Transition to the next research question
# st.caption("05 / LOUDOUN CASE STUDY")
# st.header("Loudoun County: What is driving the growth?")
# loudoun = growth[growth["FIPS"] == "51107"].iloc[0]
# col1, col2, col3 = st.columns(3)
# col1.metric("Recorded facilities in 2026", int(loudoun["data_center_count_2026"]))
# col2.metric("Additional facilities", int(loudoun["Additional facilities"]))
# col3.metric("Employment growth", f"{loudoun['employment_growth']:.2f}%")
# st.write("Loudoun stands out in both facility expansion and employment growth. Was its economy already growing before rapid data center expansion? Are nearby residents benefiting?")
# st.caption("Next investigation: longer-term employment trends, industry-specific jobs and resident employment. These questions are not answered by the current data.")
# st.divider()


st.divider()

st.subheader("Key takeaways")

st.markdown("""
Virginia counties and independent cities with recorded operating
data centers experienced **higher average employment growth**
than those without recorded operating data centers
(**5.66% vs. 2.95%**) between 2022 and 2026.

However, the Spearman correlation between data center expansion
and employment growth is **+0.17 (weak)**, suggesting that
adding more data centers does not necessarily lead to greater
employment growth.

Other factors, such as existing industries, workforce
availability, population growth, and local economic conditions,
may contribute to these differences. Additionally, employment
data covers all industries included in QCEW, not just data
center jobs, so this relationship should not be interpreted
as causation.
""")

st.divider()

st.caption("This analysis is based on Cleanview, BLS QCEW, and U.S. Census county boundaries. County and independent city records are matched by FIPS. Employment growth compares quarterly average workplace employment in Q2 2022 and Q2 2026. Facility counts are reconstructed from currently operating records with known opening years; missing years and closed facilities are not captured in the historical series. " \
"Facility opening months are unavailable: calendar-year facility counts may include openings " \
"after the employment comparison quarter. County boundaries are simplified and may introduce near-border assignment errors." \
" Group means and medians are unweighted; correlation is descriptive, not causal." \
" QCEW measures covered jobs by workplace, not unique workers or nearby residents' employment.")
with st.expander("Sources"):
    st.markdown("""
    - Sources: Cleanview, BLS QCEW and U.S. Census county boundaries.
    - County and independent city records are matched by FIPS.
    - Employment growth compares quarterly average workplace employment in Q2 2022 and Q2 2026.
    - Facility counts are reconstructed from currently operating records with known opening years; missing years and closed facilities are not captured in the historical series.
    - Facility opening months are unavailable: calendar-year facility counts may include openings after the employment comparison quarter.
    - County boundaries are simplified and may introduce near-border assignment errors.
    - Group means and medians are unweighted; correlation is descriptive, not causal.
    - QCEW measures covered jobs by workplace, not unique workers or nearby residents' employment.
    """)


from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "raw_data"