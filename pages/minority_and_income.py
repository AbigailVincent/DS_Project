# Layer 01: Do Virginia counties with data centers have a higher racial minority percentage / lower income than the Virginia statewide average?
# Demographic Aspect (Aquila)

# -- Libraries --
import json
import re
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from shapely.geometry import mapping, shape
from shapely.ops import unary_union
from pathlib import Path

#Styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&family=Source+Sans+3:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Source Sans 3', sans-serif; }
h1, h2, h3 { font-family: 'Source Serif 4', serif !important; color: #1F2A44; }
.card { border: 1px solid #D5DAE3; border-radius: 6px; padding: 16px 20px; background: #F7F8FA; }
.card .big { font-family: 'Source Serif 4', serif; font-size: 2rem; font-weight: 700; color: #1F2A44; }
.card .small { color: #5B6475; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)

BASE_DIR = Path(__file__).parent.parent.resolve()
DATA_CENTER_CSV = BASE_DIR / "raw_data" / "_data_centers_clean.csv"     
MINORITY_CSV = BASE_DIR / "raw_data" / "minority_by_county_cleaned.csv"                                     
DATA_YEAR = "July 1, 2025"                                 
INCOME_CSV = BASE_DIR / "raw_data" / "income_by_county_cleaned.csv"           
INCOME_YEAR = "2025"                                                            
GEOJSON_URL = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"



def base_name(name):
    """'Manassas City' / 'Loudoun County' / 'Portsmouth (city)' -> 'manassas' / 'loudoun' / 'portsmouth'."""
    name = str(name).lower()
    name = re.sub(r"\(city\)|\(independent city\)", "", name)
    name = re.sub(r"\b(county|city)\b", "", name)
    return re.sub(r"[^a-z]", "", name)


@st.cache_data
def load_geojson():
    with urllib.request.urlopen(GEOJSON_URL) as f:
        gj = json.load(f)
    gj["features"] = [ft for ft in gj["features"] if str(ft["id"]).startswith("51")]  # Virginia only
    return gj


def fips_lookup(gj):
    """{(base name, 'county' or 'city'): fips}. Virginia has independent cities that share names with counties."""
    return {
        (base_name(ft["properties"]["NAME"]), ft["properties"]["LSAD"].lower()): ft["id"]
        for ft in gj["features"]
    }

# -- Area definitions --
def area_members(geo_fips, geo_name, lookup):
    code = int(geo_fips)
    if code >= 51900:                                   # combined area
        parts = [p.strip() for p in re.split(r",|\+", geo_name) if p.strip()]
        members = [lookup.get((base_name(parts[0]), "county"))]
        members += [lookup.get((base_name(p), "city")) for p in parts[1:]]
    elif code >= 51500:                                 # independent city
        members = [lookup.get((base_name(geo_name), "city"))]
    else:                                               # plain county
        members = [lookup.get((base_name(geo_name), "county"))]
    if code == 51019:                                   # Bedford County now includes the old Bedford city
        members.append(lookup.get(("bedford", "city")))
    return [m for m in members if m]


# -- Area labels --
def area_label(geo_fips, geo_name):
    code = int(geo_fips)
    if code >= 51900:
        return geo_name                                 
    if code >= 51500:
        return base_label(geo_name) + " (city)"
    return geo_name + " County"


def base_label(name):
    return re.sub(r"\s*\(Independent City\)", "", name)


@st.cache_data
def load_data(_lookup):
    # 1) income file defines the areas (single counties, independent cities, and combined areas) to then calculate minority percentages and income per capita
    income = pd.read_csv(INCOME_CSV)
    area_of = {}                                        # county/city FIPS -> area code
    areas = []
    for _, r in income.iterrows():
        members = area_members(r["GeoFIPS"], r["GeoName"], _lookup)
        for m in members:
            area_of[m] = str(int(r["GeoFIPS"]))
        areas.append({
            "area": str(int(r["GeoFIPS"])),
            "name": area_label(r["GeoFIPS"], r["GeoName"]),
            "income_total": float(r[INCOME_YEAR]) * 1000,   # file is in thousands of dollars
            "members": members,
        })
    areas = pd.DataFrame(areas)

    # 2) minority file: add people up inside each area (never average percentages)
    mino = pd.read_csv(MINORITY_CSV).rename(columns={"CTYNAME": "county", "MINORITY_PCT": "minority_pct", "TOT_POP": "population"})
    mino["fips"] = [
        _lookup.get((base_name(n), "city" if str(n).lower().endswith("city") else "county"))
        for n in mino["county"]
    ]
    mino["area"] = mino["fips"].map(area_of)
    mino["minority_pop"] = mino["population"] * mino["minority_pct"] / 100
    pop = mino.groupby("area").agg(population=("population", "sum"), minority_pop=("minority_pop", "sum")).reset_index()

    merged = areas.merge(pop, on="area", how="left")
    merged["minority_pct"] = merged["minority_pop"] / merged["population"] * 100
    merged["income_per_capita"] = merged["income_total"] / merged["population"]


    # 3) data centers -> area
    centers = pd.read_csv(DATA_CENTER_CSV)
    centers = centers.drop(columns=[c for c in centers.columns if c.startswith("Unnamed")])

    def center_fips(name):
        key = base_name(name)
        if "city" in str(name).lower():
            return _lookup.get((key, "city"))
        return _lookup.get((key, "county")) or _lookup.get((key, "city"))  # Fredericksburg, Norfolk etc. are cities only

    centers["fips"] = centers["county"].apply(center_fips)
    centers["area"] = centers["fips"].map(area_of)
    return centers, merged


@st.cache_data
def combined_geojson(_gj, member_map):
    """One shape per area: counties and cities that are combined in the income file are merged into one region."""
    shapes = {ft["id"]: shape(ft["geometry"]) for ft in _gj["features"]}
    features = []
    for area, members in member_map:
        geoms = [shapes[m] for m in members if m in shapes]
        if not geoms:
            continue
        merged_shape = unary_union([g.buffer(0.002) for g in geoms]).buffer(-0.002) if len(geoms) > 1 else geoms[0]
        features.append({"type": "Feature", "id": area, "properties": {}, "geometry": mapping(merged_shape)})
    return {"type": "FeatureCollection", "features": features}


geojson = load_geojson()
centers, areas = load_data(fips_lookup(geojson))

# Statewide benchmarks: total people / total dollars across ALL areas (population-weighted),
# so they are directly comparable to the population-weighted figures shown for data center areas.
STATE_MINORITY_PCT = areas["minority_pop"].sum() / areas["population"].sum() * 100
STATE_INCOME_PER_CAPITA = areas["income_total"].sum() / areas["population"].sum()
area_geojson = combined_geojson(geojson, tuple((a, tuple(m)) for a, m in zip(areas["area"], areas["members"])))

# -- Controls --
st.title("Minority and Income Levels By County/City in Virginia")
st.subheader("Where Virginia's data centers sit relative to minority and income levels")

view = st.radio("Map layers", ["Minority share (%)", "Income per person ($)", "Number of data centers"], horizontal=True)
statuses = st.multiselect(
    "Data center status",
    sorted(centers["status"].dropna().unique()),
    default=[s for s in centers["status"].dropna().unique() if s != "Canceled"],
)
show_dots = st.checkbox("Show individual data center sites", value=False)

# Combine everything by area
filtered = centers[centers["status"].isin(statuses)]
counts = filtered.groupby("area").size().rename("data_centers").reset_index()
merged = areas.merge(counts, on="area", how="left")
merged["data_centers"] = merged["data_centers"].fillna(0).astype(int)
merged = merged.dropna(subset=["minority_pct", "income_per_capita"])

# Map By View
if view == "Minority share (%)":
    value_col, label, scale = "minority_pct", "Minority share (%)", "Blues"
elif view == "Income per person ($)":
    value_col, label, scale = "income_per_capita", "Income per person ($)", "Greens"
else:
    value_col, label, scale = "data_centers", "Data centers", "Reds"

fig = px.choropleth_map(
    merged,
    geojson=area_geojson,
    locations="area",
    color=value_col,
    color_continuous_scale=scale,
    hover_name="name",
    hover_data={"area": False, "minority_pct": ":.1f", "income_per_capita": ":$,.0f", "data_centers": True},
    labels={"minority_pct": "Minority share (%)", "income_per_capita": "Income per person",
            "data_centers": "Data centers", value_col: label},
    map_style="carto-positron",
    center={"lat": 37.9, "lon": -78.9},
    zoom=6.2,
    opacity=0.75,
)

with_dc = merged[merged["data_centers"] > 0]
without_dc = merged[merged["data_centers"] == 0]


def weighted(df, col):
    """Population-weighted average (big areas count more, small areas less)."""
    return (df[col] * df["population"]).sum() / df["population"].sum()


corr_minority = merged["minority_pct"].corr(merged["data_centers"])
corr_income = merged["income_per_capita"].corr(merged["data_centers"])

if show_dots:
    dots = filtered.dropna(subset=["latitude", "longitude"])
    fig.add_trace(go.Scattermap(
        lat=dots["latitude"], lon=dots["longitude"], mode="markers",
        marker=dict(size=5, color="#1F2A44"),
        text=dots["project_name"] + " (" + dots["status"] + ")",
        hoverinfo="text", name="Data center sites",
    ))

fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=600, font_family="Source Sans 3")
st.plotly_chart(fig, width="stretch")

# Population-weighted averages
def pop_weighted(df, col):
    return (df[col] * df["population"]).sum() / df["population"].sum()


st.markdown("### Top 10 Areas by Number of Data Centers")
st.caption(
    "An 'area' is a county, an independent city, or a group of localities that the Bureau of Economic "
    "Analysis (BEA) reports together (for example, Prince William + Manassas + Manassas Park)."
)

top10 = merged.nlargest(10, "data_centers").copy()

# Bar chart: data center counts
bar = go.Figure(go.Bar(
    x=top10["data_centers"][::-1],
    y=top10["name"][::-1],
    orientation="h",
    marker_color="#1F2A44",
    hovertemplate="%{y}: %{x} data centers<extra></extra>",
))
bar.update_layout(
    height=420,
    margin=dict(l=0, r=0, t=10, b=0),
    xaxis_title="Number of data centers",
    template="plotly_white",
    font_family="Source Sans 3",
)
st.plotly_chart(bar, width="stretch")

# Table: how each area compares to the state
table = top10[["name", "data_centers", "minority_pct", "income_per_capita"]].rename(columns={
    "name": "Area",
    "data_centers": "Data centers",
    "minority_pct": "Minority share (%)",
    "income_per_capita": "Income per capita",
})

st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "Minority share (%)": st.column_config.NumberColumn(format="%.1f"),
        "Income per capita": st.column_config.NumberColumn(format="$%d"),
    },
)

top10_minority = pop_weighted(top10, "minority_pct")
top10_income = pop_weighted(top10, "income_per_capita")

st.write(
    f"Taken together, the 10 areas with the most data centers have a racial minority percentage of "
    f"**{top10_minority:.1f}%**, which is above the Virginia "
    f"average of **{STATE_MINORITY_PCT:.1f}%**. Their income per capita is **{top10_income:,.0f}** dollars, "
    f"also above the Virginia average of "
    f"**{STATE_INCOME_PER_CAPITA:,.0f}** dollars. Both values are population-weighted, so they describe the "
    f"typical resident of these areas rather than the overall area."
)

st.write(
    "Ten areas are a small sample, though, and a few counties with many data centers are dominating the averages."
    "To see whether the pattern holds more broadly, we would next need to calculate correlation coefficients for all areas with data centers."
)


st.caption(
    f"**Sources.** Virginia data center inventory (project-level list; each building or project is counted "
    f"once, and projects with the status Canceled are excluded unless selected above). "
    f"U.S. Census Bureau county population estimates, {DATA_YEAR}, all ages combined. "
    f"Minority population includes Hispanic residents of any race and non-Hispanic residents of any race or of two or more races other than White alone. "
    f"Bureau of Economic Analysis (BEA) personal income by county, {INCOME_YEAR}: total personal income "
    f"Combined areas follow BEA's geographic groupings, with population summed across these areas."
)