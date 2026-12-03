# Layer 03: One data center building vs. similar-scale water users
import base64
from pathlib import Path
import matplotlib.pyplot as plt
import streamlit as st

# -- Step 1: fonts and colors --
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

# -- Step 2: the numbers (all in gallons per day) --
GALLONS_PER_ACRE_FOOT = 325_851

# Data center buildings (JLARC Report 598, 2023 data, per building)
DATA_CENTERS = {
    "Typical building": 6_700_000 / 365,                  # JLARC: most use about this much or less
    "Highest-use building (2023)": 243_000_000 / 365,     # JLARC: single highest-use building
}

office_per_day = 6_700_000 / 365                          # JLARC: average large office building
golf_per_day = 66.3 * GALLONS_PER_ACRE_FOOT / 365         # median golf facility -- CONFIRM 66.3 in GCEP report
household_per_day = 400                                   # EPA WaterSense, family of four

# -- Step 3: size selector --
st.title("Water Use Comparison")
st.subheader("One Data Center vs. Other Large Water Users")

choice = st.radio("Data center size", list(DATA_CENTERS), horizontal=True)
dc_per_day = DATA_CENTERS[choice]

office_equal = dc_per_day / office_per_day
golf_equal = dc_per_day / golf_per_day
families_equal = dc_per_day / household_per_day

# -- Step 4: summary cards --
def fmt(x):
    return f"{x:,.1f}" if x < 10 else f"{x:,.0f}"

c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"<div class='card'><div class='big'>{dc_per_day:,.0f}</div><div class='small'>gallons per day</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='card'><div class='big'>{fmt(office_equal)}</div><div class='small'>large office buildings</div></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='card'><div class='big'>{fmt(golf_equal)}</div><div class='small'>median golf facilities</div></div>", unsafe_allow_html=True)
c4.markdown(f"<div class='card'><div class='big'>{fmt(families_equal)}</div><div class='small'>families of four</div></div>", unsafe_allow_html=True)
st.write("")

# -- Step 5: icon rows --
IMAGE_FOLDER = Path(__file__).parent.parent / "images"

def icon_row(image_name, value, label):
    path = IMAGE_FOLDER / image_name
    if not path.exists():
        return
    if value < 1:
        per_icon, count, note = 1, 1, "Less than one (one icon shown for scale)"
    else:
        per_icon = 1 if value <= 30 else 10 if value <= 300 else 100 if value <= 3000 else 1000
        count = max(1, round(value / per_icon))
        note = f"Each picture = {per_icon:,} "
    data = base64.b64encode(path.read_bytes()).decode()
    tag = f"<img src='data:image/png;base64,{data}' width='56'>"
    st.markdown(f"<div style='display:flex;flex-wrap:wrap;gap:8px'>{tag * count}</div>", unsafe_allow_html=True)
    st.markdown(f"**{label}**")
    st.caption(note if value < 1 else f"{note}{label.split(' ', 1)[1]}")

st.markdown(f"### One data center ({choice.lower()}) equals about")
icon_row("office.png", office_equal, f"{fmt(office_equal)} large office buildings")
icon_row("golf_course.png", golf_equal, f"{fmt(golf_equal)} median golf facilities")
icon_row("house.png", families_equal, f"{fmt(families_equal)} families of four")

# -- Step 6: bar chart --
plt.rcParams["font.family"] = "serif"
names = [f"1 data center ({choice.lower()})", "1 large office building",
         "1 median golf facility", "1 family of four"]
values = [dc_per_day, office_per_day, golf_per_day, household_per_day]

fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.barh(names, values, color=["#1F2A44", "#5B6475", "#2F7F79", "#8A93A6"])
ax.set_xscale("log")
ax.set_xlim(100, 5e6)
ax.invert_yaxis()
ax.bar_label(bars, labels=[f"{v:,.0f}" for v in values], padding=4)
ax.set_xlabel("Gallons of water per day (log scale)")
ax.set_title("Daily Water Use", fontweight="bold", loc="left")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.6)
plt.tight_layout()
st.pyplot(fig)

st.caption(
    "Sources: JLARC, Data Centers in Virginia (Report 598, 2024) for data center and "
    "large office building figures (2023 data, per building, not per campus); GCSAA water "
    "survey for golf; EPA WaterSense for households (400 gallons/day, family of four). "
    "Most Virginia data centers use about as much water as a large office building or less; "
    "a few use far more."
)
