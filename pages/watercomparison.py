# Layer 03: Comparing daily water consumption of data centers, office buildings, and households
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
.flow { display: flex; align-items: center; justify-content: center; gap: 28px;
        flex-wrap: wrap; padding: 24px 12px; border: 1px solid #D5DAE3;
        border-radius: 6px; background: #F7F8FA; }
.block { text-align: center; min-width: 130px; }
.block img { height: 100px; }
.block .num { font-family: 'Source Serif 4', serif; font-size: 2.4rem;
              font-weight: 700; color: #1F2A44; line-height: 1.1; margin-top: 6px; }
.block .lbl { color: #5B6475; font-size: 0.95rem; }
.arrow { font-size: 2.6rem; color: #8A93A6; }
.total { text-align: center; color: #5B6475; margin-top: 10px; }
</style>
""", unsafe_allow_html=True)

# -- Step 2: the numbers (all converted to gallons per day) --
# JLARC (Report 598, 2023 data): most data centers use about as much water as an
# average large office building (6.7 million gallons per year) or less.
OFFICE_PER_YEAR = 6_700_000

data_center_per_day = OFFICE_PER_YEAR / 365     # one typical data center building
office_per_day = OFFICE_PER_YEAR / 365          # one average large office building
household_per_day = 400                         # one family of four (EPA WaterSense)

# -- Step 3: the scale control --
st.title("Water Use Comparison")
st.subheader("Data Centers, Office Buildings, and Households")

n = st.radio("Number of data centers", [1, 2, 5, 10], horizontal=True)

# everything below is multiplied by the number the viewer picks
water_total = data_center_per_day * n
office_equal = water_total / office_per_day
families_equal = water_total / household_per_day

# -- Step 4: one icon per item, joined by arrows --
IMAGE_FOLDER = Path(__file__).parent.parent / "images"      # images/ sits next to pages/

def icon_block(image_name, number, label):
    path = IMAGE_FOLDER / image_name
    img = ""
    if path.exists():
        data = base64.b64encode(path.read_bytes()).decode()
        img = f"<img src='data:image/png;base64,{data}'>"
    return (f"<div class='block'>{img}"
            f"<div class='num'>{number}</div>"
            f"<div class='lbl'>{label}</div></div>")

plural = "s" if n > 1 else ""
office_plural = "s" if round(office_equal) != 1 else ""

flow = (
    icon_block("data_center.png", f"{n:,}", f"typical data center{plural}")
    + "<div class='arrow'>&rarr;</div>"
    + icon_block("office.png", f"{office_equal:,.0f}", f"large office building{office_plural}")
    + "<div class='arrow'>&rarr;</div>"
    + icon_block("house.png", f"{families_equal:,.0f}", "families of four")
)
st.markdown(f"<div class='flow'>{flow}</div>", unsafe_allow_html=True)
st.markdown(
    f"<div class='total'>Water used: about <b>{water_total:,.0f} gallons per day</b></div>",
    unsafe_allow_html=True,
)
st.write("")

# -- Step 5: the bar chart --
plt.rcParams["font.family"] = "serif"
names = [f"{n} typical data center{plural}", "1 large office building", "1 family of four"]
values = [water_total, office_per_day, household_per_day]

fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.barh(names, values, color=["#1F2A44", "#5B6475", "#8A93A6"])
ax.set_xscale("log")
ax.set_xlim(100, 1e7)
ax.invert_yaxis()
ax.bar_label(bars, labels=[f"{v:,.0f}" for v in values], padding=4)
ax.set_xlabel("Gallons of water per day (log scale)")
ax.set_title("Daily Water Use", fontweight="bold", loc="left")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.6)
plt.tight_layout()
st.pyplot(fig)

st.caption(
    "Sources: JLARC, Data Centers in Virginia (Report 598, 2024; 2023 data, per building) "
    "for data center and large office building (6.7 million gallons per year); "
    "EPA WaterSense for household (400 gallons per day, family of four). "
    "Most Virginia data centers use about as much water as a large office building or less."
)
