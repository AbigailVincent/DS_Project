# Layer 03: Comparing daily water consumption of data centers, golf facilities, and households
# -- Libraries --
import base64 # picture-> text
from pathlib import Path
import matplotlib.pyplot as plt
import streamlit as st

# -- Step 1: fonts and colors (formal look) --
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

# -- Step 2: the numbers (all converted to gallons per day) --
GALLONS_PER_ACRE_FOOT = 325_851          # 1 acre-foot = 325,851 gallons

data_center_per_day = 2_100_000_000 / 365                       # one typical data center
golf_per_day = 66.3 * GALLONS_PER_ACRE_FOOT / 365               # median U.S. golf facility (2020)
household_per_day = 400                                         # one family of four

# -- Step 3: the scale control --
st.title("Water Use Comparison")
st.subheader("Data Centers, Golf Facilities, and Households")

n = st.radio("Number of data centers", [1, 2, 5, 10], horizontal=True)

# everything below is multiplied by the number the viewer picks
water_total = data_center_per_day * n
golf_equal = water_total / golf_per_day
families_equal = water_total / household_per_day

# -- Step 4: summary cards --
col1, col2, col3 = st.columns(3)
col1.markdown(f"<div class='card'><div class='big'>{water_total:,.0f}</div><div class='small'>gallons per day</div></div>", unsafe_allow_html=True)
col2.markdown(f"<div class='card'><div class='big'>{golf_equal:,.0f}</div><div class='small'>median golf facilities</div></div>", unsafe_allow_html=True)
col3.markdown(f"<div class='card'><div class='big'>{families_equal:,.0f}</div><div class='small'>families of four</div></div>", unsafe_allow_html=True)
st.write("")

# -- Step 5: the icon rows (pictures in the images/ folder) --
IMAGE_FOLDER = Path(__file__).parent.parent / "images"      # images/ sits next to pages/

def icon_row(image_name, count, size, label, note):
    data = base64.b64encode((IMAGE_FOLDER / image_name).read_bytes()).decode()
    tag = f"<img src='data:image/png;base64,{data}' width='{size}'>"
    st.markdown(
        f"<div style='display:flex;flex-wrap:wrap;gap:8px'>{tag * count}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(f"**{label}**")
    st.caption(note)

plural = "s" if n > 1 else ""
icon_row("data_center.png", n, 110, f"{n} typical data center{plural}", f"About {water_total:,.0f} gallons per day")
st.markdown("### equals about")
icon_row("golf_course.png", round(golf_equal / 10), 56, f"{golf_equal:,.0f} median golf facilities", "Each picture = about 10 golf facilities")
icon_row("house.png", round(families_equal / 1000), 56, f"{families_equal:,.0f} families of four", "Each picture = about 1,000 families")

# -- Step 6: the bar chart --
plt.rcParams["font.family"] = "serif"
names = [f"{n} typical data center{plural}", "1 median U.S. golf facility", "1 family of four"]
values = [water_total, golf_per_day, household_per_day]

fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.barh(names, values, color=["#1F2A44", "#2F7F79", "#8A93A6"])
ax.set_xscale("log")
ax.set_xlim(100, 1e10)
ax.invert_yaxis()
ax.bar_label(bars, labels=[f"{v:,.0f}" for v in values], padding=4)
ax.set_xlabel("Gallons of water per day (log scale)")
ax.set_title("Daily Water Use", fontweight="bold", loc="left")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.6)
plt.tight_layout()
st.pyplot(fig)

st.caption(
    "Sources: JLARC (data center), GCSAA 2020 water survey (median golf facility, "
    "66.3 acre-feet per year), EPA WaterSense (household). "
    "Data center figure is for one typical facility, multiplied by the number selected."
)
