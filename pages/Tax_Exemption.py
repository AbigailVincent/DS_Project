# Sales tax exemptions vs. number of data centers, by state
# -- Libraries --
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# -- Step 1: blue and white theme with light gray accents --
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
</style>
""", unsafe_allow_html=True)

# -- Step 2: the data --
# Exemption cost: Good Jobs First, "Cloudy With a Loss of Spending Control" (April 2025),
# most recent year each state reports. Only states that disclose a figure are included.
# Data center counts: datacentermap.com/usa.
ROWS = [
    # state, abbr, data centers, exemption ($ millions), year, scope, sales tax only?
    ("Texas",      "TX", 616, 1015.6, 2025, "Two sales and use tax programs", True),
    ("Virginia",   "VA", 739,  732.8, 2024, "State sales tax only", True),
    ("Illinois",   "IL", 247,  370.6, 2023, "State and local (company-reported)", True),
    ("Georgia",    "GA", 313,  296.0, 2025, "State and local sales tax", True),
    ("Ohio",       "OH", 273,  127.4, 2025, "Sales and use tax", True),
    ("Minnesota",  "MN",  82,  114.2, 2025, "Sales and use tax", True),
    ("Washington", "WA", 123,  112.1, 2025, "State and local sales tax", True),
    ("Tennessee",  "TN",  65,  103.6, 2025, "State and local sales tax", True),
]
df = pd.DataFrame(ROWS, columns=["State", "Abbr", "Data centers", "Exemption ($M)",
                                 "Year", "Scope", "Sales tax only"])

# -- Step 3: title and controls --
st.title("Sales Tax Exemptions and Data Centers")
st.subheader("Do states with more data centers give up more tax revenue?")

scale = st.radio("Axis scale", ["Linear", "Log"], horizontal=True)

data = df
x = data["Data centers"].to_numpy(dtype=float)
y = data["Exemption ($M)"].to_numpy(dtype=float)

# -- Step 4: correlation numbers --
r = np.corrcoef(x, y)[0, 1]
# rank correlation = Pearson correlation of the ranks (avoids needing scipy)
spearman = data["Data centers"].rank().corr(data["Exemption ($M)"].rank())

m1, m2, m3, m4 = st.columns(4)
m1.metric("Correlation (r)", f"{r:.2f}")
m2.metric("R-squared", f"{r**2:.2f}")
m3.metric("Rank correlation", f"{spearman:.2f}")
m4.metric("States shown", f"{len(data)}")

# -- Step 5: scatter plot with a trend line --
if scale == "Log":
    slope, intercept = np.polyfit(np.log10(x), np.log10(y), 1)
    xs = np.logspace(np.log10(x.min()) - 0.05, np.log10(x.max()) + 0.05, 60)
    ys = 10 ** (intercept + slope * np.log10(xs))
else:
    slope, intercept = np.polyfit(x, y, 1)
    xs = np.linspace(0, x.max() * 1.05, 60)
    ys = intercept + slope * xs

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=xs, y=ys, mode="lines", name="Trend",
    line=dict(color="#9CCBE9", width=3, dash="dash"), hoverinfo="skip",
))
fig.add_trace(go.Scatter(
    x=data["Data centers"], y=data["Exemption ($M)"],
    mode="markers+text", text=data["Abbr"], textposition="top center",
    textfont=dict(color="#0B3C5D", size=13),
    marker=dict(size=16, color="#0076b5", line=dict(color="#FFFFFF", width=1.5)),
    customdata=np.stack([data["State"], data["Year"], data["Scope"]], axis=-1),
    hovertemplate=("<b>%{customdata[0]}</b><br>%{x:,} data centers<br>"
                   "$%{y:,.1f} million in exemptions (%{customdata[1]})<br>"
                   "%{customdata[2]}<extra></extra>"),
    name="States",
))
fig.update_layout(
    paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", height=520, showlegend=False,
    margin=dict(l=10, r=10, t=10, b=10),
    xaxis=dict(title="Number of data centers", type="log" if scale == "Log" else "linear",
               gridcolor="#E8ECF0", zeroline=False, linecolor="#C9D2DB"),
    yaxis=dict(title="Sales tax exemptions ($ millions per year)",
               type="log" if scale == "Log" else "linear",
               gridcolor="#E8ECF0", zeroline=False, linecolor="#C9D2DB"),
    hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#0076b5",
                    font=dict(color="#0B3C5D", size=14)),
)
if scale == "Log":
    # clean, evenly readable tick labels (Plotly's default log ticks show stray digits like 2, 3, 5)
    fig.update_xaxes(tickvals=[50, 100, 200, 500, 1000],
                     ticktext=["50", "100", "200", "500", "1,000"],
                     range=[np.log10(40), np.log10(1000)])
    fig.update_yaxes(tickvals=[100, 200, 500, 1000, 2000],
                     ticktext=["$100M", "$200M", "$500M", "$1B", "$2B"],
                     range=[np.log10(70), np.log10(1500)])
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
if scale == "Log":
    st.caption("Log scale: each step up an axis is a multiplication, not a fixed addition, "
               "so equal distances mean equal percentage differences.")

# -- Step 6: plain-language reading and cautions --
st.markdown(
    f"<div class='note'><b>What this shows:</b> across these {len(data)} states, those with more "
    f"data centers tend to forgo more sales tax revenue (r = {r:.2f}). The relationship is strong, "
    "but it rests on only a handful of states, and Texas and Virginia pull the line toward them. "
    "A strong correlation does not prove that data center count alone causes the loss: the cost "
    "also depends on how much equipment each facility buys and on each state's tax rules."
    "</div>",
    unsafe_allow_html=True,
)
st.write("")

st.subheader("The data behind the chart")
st.dataframe(
    data[["State", "Data centers", "Exemption ($M)", "Year", "Scope"]]
    .sort_values("Exemption ($M)", ascending=False).reset_index(drop=True),
    width="stretch", hide_index=True,
)

st.caption(
    "Sources: Good Jobs First, Cloudy With a Loss of Spending Control (April 2025), for the most "
    "recent annual exemption cost each state reports; datacentermap.com/usa for data center counts. "
    "Only states that disclose a figure are shown, and years and scope differ by state "
    "(some include local taxes). Many states do not "
    "report this, so this is not a complete picture of all states."
)
