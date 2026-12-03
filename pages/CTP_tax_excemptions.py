# Layer 02: State sales tax revenue lost to data center exemptions (state share only)

# -- Import Libraries --
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import streamlit as st

# -- Virginia estimate (set to False to leave Virginia out) --
INCLUDE_VIRGINIA_ESTIMATE = True
# Virginia's official report (RD40) gives $1.94B for FY2025, state + local combined, no state-only split.
# JLARC (FY2023): state portion about $683M of $928.6M total (~74%). Applied here as an ESTIMATE.
VA_TOTAL_FY2025_M = 1941.39
VA_STATE_SHARE = 683 / 928.6

# -- Load CSV --
df = pd.read_csv("raw_data/verified_data_center_tax_exemptions_by_state.csv")

# -- Data Cleaning --
all_states = df[df["cost_type"] != "benchmark"].copy()

# Keep only states that report the state's share by itself (Virginia handled separately)
states = all_states[all_states["state"].str.strip().str.lower() != "virginia"]
states = states.dropna(subset=["annual_cost_state_only_usd"]).copy()
states["value"] = states["annual_cost_state_only_usd"] / 1_000_000
states["label"] = states["state"] + " (" + states["year"].astype(str) + ")"
states["estimate"] = False
states = states[["label", "value", "estimate"]]

if INCLUDE_VIRGINIA_ESTIMATE:
    va = pd.DataFrame([{
        "label": "Virginia (FY2025, est.)",
        "value": VA_TOTAL_FY2025_M * VA_STATE_SHARE,
        "estimate": True,
    }])
    states = pd.concat([states, va], ignore_index=True)

states = states.sort_values("value", ascending=True)    # largest on top
median = states["value"].median()

# States left out because they only report a combined (state + local) number
shown = set(states["label"].str.split(" \\(").str[0])
left_out = sorted(set(all_states["state"]) - shown)

# -- Page and chart --
NAVY, RED, LIGHT_RED = "#1F2A44", "#C0392B", "#E6B0AA"

st.title("State Sales Tax Lost to Data Center Exemptions")
st.write("How much sales tax revenue each state gives up per year (the state's share only).")

plt.rcParams["font.family"] = "serif"
fig, ax = plt.subplots(figsize=(9, max(4, 0.55 * len(states))))
bars = ax.barh(states["label"], states["value"], color=NAVY)

labels = []
for bar, est, v in zip(bars, states["estimate"], states["value"]):
    if est:
        bar.set_facecolor(LIGHT_RED)
        bar.set_edgecolor(RED)
        bar.set_hatch("//")
        labels.append(f"~${v:,.0f}M (estimate)")
    else:
        labels.append(f"${v:,.0f}M")
ax.bar_label(bars, labels=labels, padding=4)

ax.axvline(median, linestyle="--", color="#8A93A6", linewidth=2)
ax.set_xlim(0, states["value"].max() * 1.3)
ax.set_xlabel("Annual state sales tax lost (millions of dollars)")
ax.set_title("State Sales Tax Lost to Data Center Exemptions", fontweight="bold", loc="left")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.6)

legend_items = [Patch(color=NAVY, label="Reported state sales tax")]
if INCLUDE_VIRGINIA_ESTIMATE:
    legend_items.append(Patch(facecolor=LIGHT_RED, edgecolor=RED, hatch="//",
                              label="Virginia estimate (see note)"))
legend_items.append(Line2D([0], [0], color="#8A93A6", linestyle="--", linewidth=2,
                           label=f"Median (${median:,.0f}M)"))
ax.legend(handles=legend_items, frameon=False, loc="lower right")
plt.tight_layout()
st.pyplot(fig)

st.caption(
    "Shows only the state's share of lost sales tax. Years differ by state. "
    "Virginia's official report gives $1.94B for FY2025 combined state and local; the state-only "
    "bar is an estimate using JLARC's FY2023 state share (about 74%). "
    "Sources: state agencies, Good Jobs First, Virginia Dept. of Taxation, JLARC."
)
if left_out:
    st.write("**Not shown (they report only a combined state + local figure, or none):** "
             + ", ".join(left_out))
