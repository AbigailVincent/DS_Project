# Layer 02: Sales tax exemption cost for data centers, by state

# -- Import Libraries --
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import streamlit as st

# -- Load CSV --
df = pd.read_csv("raw_data/verified_data_center_tax_exemptions_by_state.csv")

# -- Data Cleaning --
# Drop benchmark rows, and states with no annual number (e.g., Indiana is cumulative only)
states = df[df["cost_type"] != "benchmark"].copy()
states = states.dropna(subset=["annual_cost_millions"])

# -- Controls --
st.title("Sales Tax Exemption Cost by State")
view = st.radio("Show", ["Best available figure", "State sales tax only"], horizontal=True)

if view == "State sales tax only":
    states = states.dropna(subset=["annual_cost_state_only_usd"]).copy()
    states["value"] = states["annual_cost_state_only_usd"] / 1_000_000
else:
    states["value"] = states["annual_cost_millions"]

states = states.sort_values("value", ascending=True)   # largest ends up on top
states["label"] = states["state"] + " (" + states["year"].astype(str) + ")"
median = states["value"].median()

# -- Colors --
NAVY, TEAL, RED = "#1F2A44", "#2F7F79", "#C0392B"

def pick_color(row):
    if row["state"].strip().lower() == "virginia":
        return RED
    if view == "Best available figure" and row["cost_basis"] != "state":
        return TEAL          # includes local and/or property tax
    return NAVY              # state sales tax only

colors = states.apply(pick_color, axis=1).tolist()

# -- Bar Graph --
plt.rcParams["font.family"] = "serif"
fig, ax = plt.subplots(figsize=(9, max(4, 0.5 * len(states))))
bars = ax.barh(states["label"], states["value"], color=colors)
ax.bar_label(bars, labels=[f"${v:,.0f}M" for v in states["value"]], padding=4)
ax.axvline(median, linestyle="--", color="#8A93A6", linewidth=2)

ax.set_xlim(0, states["value"].max() * 1.15)   # room for the labels
ax.set_xlabel("Annual exemption cost (millions of dollars)")
ax.set_title("Data Center Sales Tax Exemption Cost by State", fontweight="bold", loc="left")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.6)

legend_items = [Patch(color=RED, label="Virginia"),
                Patch(color=NAVY, label="State sales tax only")]
if view == "Best available figure":
    legend_items.append(Patch(color=TEAL, label="Includes local and/or property tax"))
legend_items.append(Line2D([0], [0], color="#8A93A6", linestyle="--", linewidth=2,
                           label=f"Median of {len(states)} states (${median:,.0f}M)"))
ax.legend(handles=legend_items, frameon=False, loc="lower right")

plt.tight_layout()
st.pyplot(fig)

st.caption(
    "Sources: state agencies and Good Jobs First (see CSV for each source). "
    "Years differ by state; Iowa (2020) is the latest it disclosed. "
    "Only states with an annual figure are shown; Indiana is omitted because only a "
    "cumulative 2019-2025 figure ($655.6M) is available."
)

st.write("**States shown:** " + ", ".join(sorted(states["state"])))
