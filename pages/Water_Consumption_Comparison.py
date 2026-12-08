# Layer 03: Comparing daily water consumption of data centers, Olympic-sized pools, and households
# -- Libraries --
import base64 # picture-> text
from pathlib import Path
import matplotlib.pyplot as plt
import streamlit as st

# -- Step 1: fonts and colors (formal blue look) --
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&family=Source+Sans+3:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Source Sans 3', sans-serif; color: #12324A; }
.stApp { background-color: #F2F8FC; }
h1 { font-family: 'Source Serif 4', serif !important; color: #0B3C5D !important; }
h2, h3 { font-family: 'Source Serif 4', serif !important; color: #0076b5 !important; }
.flow { display: flex; align-items: center; justify-content: center; gap: 8px;
        flex-wrap: nowrap; padding: 16px 8px; border: 1px solid #BBD7EA;
        border-radius: 6px; background: #E3F1FA; }
.block { text-align: center; min-width: 0; flex: 1 1 0; }
.block img { height: 70px; max-width: 100%; object-fit: contain; }
.block .num { font-family: 'Source Serif 4', serif; font-size: 1.7rem;
              font-weight: 700; color: #0B3C5D; line-height: 1.1; margin-top: 6px; }
.block .lbl { color: #0B3C5D; font-size: 0.8rem; }
.block .gal { color: #3F6F8F; font-size: 0.68rem; margin-top: 2px; }
.arrow { text-align: center; color: #5BA3CF; flex: 0 0 auto; }
.arrow .sym { font-size: 1.8rem; line-height: 1; }
.arrow .txt { font-size: 0.65rem; max-width: 70px; }
.total { text-align: center; color: #3F6F8F; margin-top: 10px; }
</style>
""", unsafe_allow_html=True)

# -- Step 2: the numbers (all in gallons per day, except the pool, which is a volume) --
# LBNL 2024 United States Data Center Energy Usage Report: about 47.67 million gallons/day.
DATA_CENTER_PER_DAY = 47_670_000
POOL_GALLONS = 660_000          # one Olympic-sized swimming pool
HOUSEHOLD_PER_DAY = 400         # one family of four (EPA WaterSense)

# -- Step 3: the title and the scale control --
st.title("Water Use Comparison")
st.subheader("Data Centers, Olympic-Sized Pools, and Households")

n = st.radio("Number of data centers", [1, 2, 3, 4, 5], horizontal=True)

# everything below is multiplied by the number the viewer picks
water_total = DATA_CENTER_PER_DAY * n
pools_equal = water_total / POOL_GALLONS
families_equal = water_total / HOUSEHOLD_PER_DAY
plural = "s" if n > 1 else ""

# -- Step 4: one icon per item, joined by arrows --
IMAGE_FOLDER = Path(__file__).parent.parent / "images"      # images/ sits next to pages/

def icon_block(image_name, number, label, detail):
    path = IMAGE_FOLDER / image_name
    img = ""
    if path.exists():
        data = base64.b64encode(path.read_bytes()).decode()
        img = f"<img src='data:image/png;base64,{data}'>"
    return (f"<div class='block'>{img}"
            f"<div class='num'>{number}</div>"
            f"<div class='lbl'>{label}</div>"
            f"<div class='gal'>{detail}</div></div>")

def arrow(text):
    return f"<div class='arrow'><div class='sym'>&rarr;</div><div class='txt'>{text}</div></div>"

pool_plural = "s" if round(pools_equal) != 1 else ""

flow = (
    icon_block("data_center.png", f"{water_total / 1e6:,.2f} million", "gallons of water per day",
               f"used by {n} data center{plural}")
    + arrow("about the same as")
    + icon_block("pool.png", f"{pools_equal:,.0f}", f"Olympic-sized pool{pool_plural}",
                 f"about {POOL_GALLONS:,.0f} gallons each")
    + arrow("or about")
    + icon_block("house.png", f"{families_equal:,.0f}", "families of four",
                 f"about {HOUSEHOLD_PER_DAY:,.0f} gallons/day each")
)
st.markdown(f"<div class='flow'>{flow}</div>", unsafe_allow_html=True)
st.markdown(
    f"<div class='total'>Water used by {n} data center{plural}: "
    f"about <b>{water_total:,.0f} gallons per day</b></div>",
    unsafe_allow_html=True,
)
st.write("")

# -- Step 5: background text --
st.subheader("Background on Data Center Water Usage:")
st.write(
    "Data Centers’ water usage varies, because not all data centers are built/operated the same way. "
    "Some are relatively small facilities, while others are huge buildings that support thousands of "
    "servers and require substantial cooling. Data centers generate an enormous amount of heat, they "
    "need cooling systems to prevent overheating the servers. There are different cooling techniques "
    "among data centers. Evaporative cooling uses the natural drop in temperature than happens when "
    "water evaporates from liquid to vapor, it’s best used at facilities in hot and dry climates. "
    "Air cooling uses fans, air conditioners, and airflow layouts to pull heat from servers out of the "
    "building; it's best used in smaller facilities. Liquid cooling uses water, glycol mixtures, and "
    "non-conductive dielectric fluids to absorb and move heat from the servers, it’s best used for "
    "high density workloads, like AI training. The most common cooling type among data centers is air "
    "cooling. So data centers vary with facility size, cooling type, and workload so water usage varies vastly."
)

st.subheader("Why is it so difficult to find public information on data center water usage?")
st.write(
    "Individual data centers rarely report their own water usage because there is no centralized federal "
    "mandate requiring it, water rules are left to states of local utilities. Developers treat water "
    "figures as competitive secrets. Economic development officials commonly sign nondisclosure "
    "agreements (NDA) to keep project details out of public view. They sign them for multiple reasons: "
    "secrecy with which sites are being considered and quiet negotiations before public debate ramps up. "
    "Public records requests to 31 Virginia data center localities found that 25 signed NDAs with data "
    "centers, over 80%. There is not a lot of transparency among data centers and the officials involved."
)
st.write("")

# -- Step 6: the bar chart --
plt.rcParams["font.family"] = "serif"
names = [f"{n} data center{plural} (per day)", "1 Olympic-sized pool", "1 family of four (per day)"]
values = [water_total, POOL_GALLONS, HOUSEHOLD_PER_DAY]

fig, ax = plt.subplots(figsize=(9, 4))
fig.patch.set_facecolor("#F2F8FC")
ax.set_facecolor("#F2F8FC")
bars = ax.barh(names, values, color=["#0B3C5D", "#0076b5", "#7FB8DA"])
ax.set_xscale("log")
ax.set_xlim(100, 3e9)
ax.invert_yaxis()
ax.bar_label(bars, labels=[f"{v:,.0f}" for v in values], padding=4, color="#0B3C5D")
ax.set_xlabel("Gallons of water (log scale)", color="#0B3C5D")
ax.set_title("Daily Water Use", fontweight="bold", loc="left", color="#0076b5")
ax.tick_params(colors="#0B3C5D")
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#8FB9D6")
ax.grid(axis="x", linestyle=":", alpha=0.6, color="#8FB9D6")
plt.tight_layout()
st.pyplot(fig)

st.caption(
    "Sources: Lawrence Berkeley National Laboratory, 2024 United States Data Center Energy Usage "
    "Report (about 47.67 million gallons of water per day for data centers); "
    "Olympic-sized swimming pool volume of about 660,000 gallons; "
    "EPA WaterSense for household (400 gallons per day, family of four)."
)
