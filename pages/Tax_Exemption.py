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
.section { color: #2B3A4A; font-size: 1.02rem; line-height: 1.65; }
.section p { margin: 0 0 12px 0; }
.section b { color: #0B3C5D; }
.conclusion { background: #F3F8FC; border: 1px solid #D5E6F2; border-left: 5px solid #0076b5;
              border-radius: 4px; padding: 18px 22px; color: #1F3347; font-size: 1.02rem;
              line-height: 1.65; }
a { color: #0076b5; }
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

m1, m2, m3 = st.columns(3)
m1.metric("Correlation (r)", f"{r:.2f}")
m2.metric("R-squared", f"{r**2:.2f}")
m3.metric("States shown", f"{len(data)}")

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
    font=dict(family="Source Sans 3, sans-serif", color="#2B3A4A", size=14),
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

# -- Step 6: what the numbers mean, context, and conclusion --
st.write("")
st.subheader("What the numbers mean")
st.markdown(
    f"""<div class='section'>
<p><b>Correlation, r</b> measures how closely two objects move together on a scale from -1 to 1.
A value near 1 means that when one goes up, the other almost always goes up too. A value near 0
means no clear relationship. Here r is {r:.2f}, a strong positive link between the number of data
centers and the tax revenue a state gives up.</p>
<p><b>R-squared</b> is r multiplied by itself. It tells you how much of the variation in one measure
is explained by the other. Here, it answers the question: how much of the difference between states
is explained by their data center counts? An R-squared of {r**2:.2f} means about {r**2:.0%} of the difference in
exemption cost between these states lines up with differences in their data center counts. The
remaining {1 - r**2:.0%} comes from other factors such as each state's tax rules and facility size.</p>
<p><b>Linear axis</b> means the ruler adds the same amount each step. Texas and Virginia are much
bigger than other states, so they use up most of the chart, and the smaller states get squeezed
into a corner, where they're hard to tell apart.</p>
<p><b>Log axis</b> means the ruler multiplies each step instead. That gives the small states room,
so you can see each one.</p>
</div>""",
    unsafe_allow_html=True,
)

st.subheader("Context")
st.markdown(
    """<div class='section'>
<p>Approximately 40 states offer tax breaks or perks to attract data centers. The most common type
is sales tax exemption for materials and technology purchased (initially/ ongoing basis). Some
states also give data centers personalized rates for utilities, breaks for property taxes,
equipment tax breaks, or corporate income taxes (dollar for dollar discount off an income tax bill
when it does things the government wants to encourage). Economic development shouldn't compromise
a state's ability to collect revenue on services that directly affect the government and
community. Some states sought to end grants for data centers for reasons including negative
impacts on energy and water affordability, health, and environment of communities. Legislation to
scale back grants for data centers were considered and failed in most recent legislation sessions
in 17 states. These state legislation sessions also sought to address the already rising energy
bills, their fossil fuel use ramps up air, climate, water and noise pollution.</p>
<p>Source: <a href="https://www.cbpp.org/blog/states-began-scaling-back-expensive-subsidies-for-data-centers-in-this-years-legislative" target="_blank">Center on Budget and Policy Priorities</a></p>
</div>""",
    unsafe_allow_html=True,
)

st.subheader("Conclusion")
st.markdown(
    f"""<div class='conclusion'>Across the eight states that report their costs, states with more
data centers give up more sales tax revenue. Texas and Virginia, which host the most data centers,
also forgo the most, at roughly $1 billion and $730 million a year. Smaller hosts such as
Tennessee, Minnesota and Washington sit near $100 million each. The correlation is strong at
{r:.2f}. Some states fall off the pattern. Ohio, for example, has many data centers but a smaller
exemption cost than its count would suggest, which shows that tax rules and how much equipment
each facility buys also matter. This is a small sample covering only the states that disclose
their costs, and the figures come from different years, so the true national cost is likely
higher. The chart shows a link between data center count and revenue lost, not proof that one
causes the other.</div>""",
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
    "recent annual exemption cost each state reports; datacentermap.com/usa for data center counts; "
    "Center on Budget and Policy Priorities for the background on state incentives. "
    "Only states that disclose a figure are shown, and years and scope differ by state "
    "(some include local taxes). Many states do not "
    "report this, so this is not a complete picture of all states."
)
