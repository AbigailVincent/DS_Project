"""Shared helpers for the census-tract level pages (race + income).
NOT inside pages/, so Streamlit doesn't treat it as a page.
"""
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

BASE_DIR = Path(__file__).parent.resolve()
RAW_DIR = BASE_DIR / "raw_data"
DATA_CENTER_CSV = RAW_DIR / "_data_centers_clean.csv"
RACE_CSV = RAW_DIR / "race_tract.csv"      # 2020 Census, P9, tract level
INCOME_CSV = RAW_DIR / "income_tract.csv"      # 2020 ACS 5-year, S1903, tract level

# 2020 Virginia census tract boundaries (Census cartographic boundary file, 1:500k), downloaded once and cached.
TRACT_GEOJSON_URL = ("https://raw.githubusercontent.com/loganpowell/census-geojson/master/"
                     "GeoJSON/500k/2020/51/tract.json")
TRACT_GEOJSON_CACHE = RAW_DIR / "va_tracts_2020.geojson"


def apply_style():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&family=Source+Sans+3:wght@400;600&display=swap');
    html, body, [class*="css"] { font-family: 'Source Sans 3', sans-serif; color: #2B3A4A; }
    .stApp { background-color: #FFFFFF; }
    h1 { font-family: 'Source Serif 4', serif !important; color: #0B3C5D !important; }
    h2, h3 { font-family: 'Source Serif 4', serif !important; color: #0076b5 !important; }
    .note { background: #F3F5F7; border: 1px solid #E1E5EA; border-radius: 6px;
            padding: 14px 18px; color: #4A5666; font-size: 0.95rem; line-height: 1.55; }
    [data-testid="stMetricValue"] { color: #0B3C5D; font-family: 'Source Serif 4', serif; }
     .card { border: 1px solid transparent; border-radius: 8px; padding: 14px 16px; margin-bottom: 12px; }
    .card.with-dc { background: #EAF4FB; border-color: #B9DCF0; border-top: 4px solid #0076b5; }
    .card.no-dc, .card.stat { background: #F3F5F7; border-color: #E1E5EA; border-top: 4px solid #8A97A8; }
    .card.stat { border-top-color: #0B3C5D; }
    .card .label { font-weight: 600; }
    .card .big { font-family: 'Source Serif 4', serif; font-size: 2rem; color: #0B3C5D; }
    .card .small { font-size: 0.85rem; color: #5B6475; }
    </style>
    """, unsafe_allow_html=True)


def card(col, label, big, delta=None, delta_color="#5B6475", small=""):
    d = f'<div class="delta" style="color:{delta_color}">{delta}</div>' if delta else ""
    col.markdown(f'<div class="card"><div class="label">{label}</div><div class="big">{big}</div>{d}'
                 f'<div class="small">{small}</div></div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------- Map boundaries by tract
@st.cache_data(show_spinner="Loading tract boundaries (first run downloads ~4.5 MB, then it's cached)...")
def load_tract_geojson():
    if TRACT_GEOJSON_CACHE.exists():
        with open(TRACT_GEOJSON_CACHE) as f:
            return json.load(f)
    with urllib.request.urlopen(TRACT_GEOJSON_URL, timeout=120) as f:
        raw = json.load(f)
    features = []
    for ft in raw["features"]:
        p = ft["properties"]
        features.append({
            "type": "Feature", "id": p["GEOID"],
            "properties": {"tract": p["GEOID"], "name": f'{p["NAMELSAD"]}, {p["NAMELSADCO"]}'},
            "geometry": ft["geometry"],
        })
    gj = {"type": "FeatureCollection", "features": features}
    RAW_DIR.mkdir(exist_ok=True)
    with open(TRACT_GEOJSON_CACHE, "w") as f:
        json.dump(gj, f, separators=(",", ":"))
    return gj


def tract_names(gj):
    return pd.DataFrame([{"tract": ft["id"], "name": ft["properties"]["name"]} for ft in gj["features"]])

def finish_map(fig):
    """Shared map cleanup: faint tract boundaries, no basemap, so only Virginia's tracts are drawn."""
    fig.update_traces(selector=dict(type="choroplethmap"),
                      marker_line_width=0.4, marker_line_color="rgba(43, 58, 74, 0.2)")
    fig.update_layout(map_style="white-bg", margin=dict(l=0, r=0, t=0, b=0), height=600,
                      font_family="Source Sans 3")
    return fig

# ----------------------------------------------------------------------------- data centers
@st.cache_data
def load_centers(_gj):
    """Data centers with a 'tract' column found by point-in-polygon on the lat/lon."""
    centers = pd.read_csv(DATA_CENTER_CSV)
    centers = centers.drop(columns=[c for c in centers.columns if c.startswith("Unnamed")])
    centers["tract"] = None
    ok = centers["latitude"].notna() & centers["longitude"].notna()
    ids = [ft["id"] for ft in _gj["features"]]
    polys = [shape(ft["geometry"]) for ft in _gj["features"]]
    tree = STRtree(polys)
    for i in centers.index[ok]:
        pt = Point(centers.at[i, "longitude"], centers.at[i, "latitude"])
        hits = tree.query(pt, predicate="within")
        if len(hits):
            centers.at[i, "tract"] = ids[hits[0]]
        else:
            # Point sits in a sliver outside the generalized boundary (shorelines): use nearest tract if within ~1 km
            j = tree.nearest(pt)
            if polys[j].distance(pt) < 0.01:
                centers.at[i, "tract"] = ids[j]
    return centers


# ----------------------------------------------------------------------------- census file readers
def _read_census(path):
    """Raw Census download: a code header row, then a label row, then data. BOM-safe."""
    raw = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
    raw = raw[raw["GEO_ID"].str.match(r"^1400000US\d{11}$", na=False)].copy()   # drops the label row
    raw["tract"] = raw["GEO_ID"].str[-11:]
    return raw


def _num(s):
    """Census text -> number. '250,000+' = top-coded (250000), '2,500-' = bottom-coded (2500), '-' etc. = missing."""
    s = s.astype(str).str.strip().str.replace(r"[,$]", "", regex=True)
    s = s.str.replace(r"^(\d+)[+-]$", r"\1", regex=True)
    return pd.to_numeric(s, errors="coerce")


# Census P9 Columns to Labels (Hispanic or Latino, and Not Hispanic or Latino by Race), 2020 Decennial
MINORITY_LABEL = "All minority groups combined (everyone except non-Hispanic White)"

# label: (P9 column, how it reads in a sentence: "X% of residents ____")
_RACE_INFO = {
    "White (non-Hispanic)": ("P9_005N", "are non-Hispanic White"),
    "Black or African American": ("P9_006N", "are Black or African American"),
    "American Indian / Alaska Native": ("P9_007N", "are American Indian or Alaska Native"),
    "Asian": ("P9_008N", "are Asian"),
    "Native Hawaiian / Pacific Islander": ("P9_009N", "are Native Hawaiian or Pacific Islander"),
    "Some other race": ("P9_010N", "identify with some other race"),
    "Two or more races": ("P9_011N", "identify as two or more races"),
    "Hispanic or Latino": ("P9_002N", "are Hispanic or Latino"),
}
RACE_GROUPS = {label: code for label, (code, _) in _RACE_INFO.items()}
RACE_PHRASE = {
    MINORITY_LABEL: "belong to a racial or ethnic minority group (anyone other than non-Hispanic White)",
    **{label: phrase for label, (_, phrase) in _RACE_INFO.items()},
}


@st.cache_data
def load_race(_gj):
    raw = _read_census(RACE_CSV)
    raw = raw[raw["tract"].isin({ft["id"] for ft in _gj["features"]})]
    out = pd.DataFrame({"tract": raw["tract"].values, "population": _num(raw["P9_001N"]).values})
    for label, code in RACE_GROUPS.items():
        out[label] = _num(raw[code]).values
    out = out[out["population"] > 0].copy()            # empty tracts have no shares
    out[MINORITY_LABEL] = out["population"] - out["White (non-Hispanic)"]
    return out.merge(tract_names(_gj), on="tract").drop_duplicates("tract")


# Census S1903 (Median household income by tract), ACS 12-month tract level records
@st.cache_data
def load_income(_gj):
    raw = _read_census(INCOME_CSV)
    raw = raw[raw["tract"].isin({ft["id"] for ft in _gj["features"]})]
    out = pd.DataFrame({
        "tract": raw["tract"].values,
        "households": _num(raw["S1903_C01_001E"]).values,          # number of households
        "median_income": _num(raw["S1903_C03_001E"]).values,       # median household income (dollars)
    })
    return out.merge(tract_names(_gj), on="tract").drop_duplicates("tract")


# ----------------------------------------------------------------------------- stats helpers
def weighted_mean(df, col, weight):
    d = df[[col, weight]].dropna()
    return np.nan if d[weight].sum() == 0 else (d[col] * d[weight]).sum() / d[weight].sum()


def corr_stats(x, y):
    """Correlation between two columns across tracts. Called by both pages.
    Returns: r (Pearson), rho (Spearman), p (p-value for rho), n (tracts used)."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(d) < 3 or d["x"].nunique() < 2 or d["y"].nunique() < 2:
        return np.nan, np.nan, np.nan, len(d)
    r = d["x"].corr(d["y"])
    rho, p = d["x"].rank().corr(d["y"].rank()), np.nan
    try:
        from scipy.stats import spearmanr
        rho, p = spearmanr(d["x"], d["y"])
    except Exception:
        pass
    return r, rho, p, len(d)


def strength(r):
    a = round(abs(r), 2)          # judge the number as displayed (+0.10 shows as 0.10, so it is "weak", not "negligible")
    return "negligible" if a < 0.1 else "weak" if a < 0.3 else "moderate" if a < 0.5 else "strong"


def add_dc_metrics(df, filtered_centers):
    counts = filtered_centers.dropna(subset=["tract"]).groupby("tract").size().rename("data_centers")
    df = df.merge(counts, left_on="tract", right_index=True, how="left")
    df["data_centers"] = df["data_centers"].fillna(0).astype(int)
    df["has_dc"] = (df["data_centers"] > 0).astype(int)
    return df


def groups(df):
    """Tract groups used for every comparison: (label, subset)."""
    return [
        ("Virginia (all tracts)", df),
        ("Tracts with no data centers", df[df["data_centers"] == 0]),
        ("Tracts with 1+ data centers", df[df["data_centers"] >= 1])
    ]


def sig_phrase(p, rho):
    """Plain-English reading of a p-value that doesn't oversell tiny effects."""
    if pd.isna(p):
        return ""
    if p >= 0.05:
        return "and it is not distinguishable from zero at the 5% level"
    if round(abs(rho), 2) < 0.10:
        return "and although it is statistically detectable (p < 0.05, helped by the large number of tracts), the effect is tiny"
    return "while the p-value is statistically significant (p < 0.05)"