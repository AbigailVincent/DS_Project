
# Main page: Data Center Footprint
# -- Libraries --
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Data Center Footprint", layout="wide")


def home():
    # -- Step 1: blue and white theme with light gray accents --
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&family=Source+Sans+3:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Source Sans 3', sans-serif; color: #2B3A4A; }
.stApp { background-color: #FFFFFF; }

.hero { position: relative; text-align: center; padding: 40px 12px 28px 12px; }
.hero svg { position: absolute; top: 50%; left: 50%; height: 270px;
            transform: translate(-50%, -50%) rotate(12deg); opacity: 0.16; z-index: 0; }
.hero h1 { position: relative; z-index: 1; margin: 0;
           font-family: 'Source Serif 4', serif; font-weight: 700;
           font-size: 3.6rem; color: #0076b5; }

.pitch { text-align: center; font-family: 'Source Serif 4', serif; font-weight: 600;
         font-size: 1.5rem; color: #0B3C5D; margin: 6px 0 14px 0; }
.definition { max-width: 780px; margin: 0 auto 24px auto; text-align: center;
              font-size: 1.1rem; line-height: 1.6; color: #4A5666;
              background: #F3F5F7; border: 1px solid #E1E5EA; border-radius: 6px;
              padding: 18px 22px; }
.map-title { text-align: center; font-family: 'Source Serif 4', serif;
             font-size: 1.4rem; color: #0076b5; margin-top: 8px; }
</style>
""", unsafe_allow_html=True)

    # -- Step 2: title with a chip-style footprint behind it --
    # The foot outline has chip "pins" along its edge and circuit traces inside it.
    FOOTPRINT = """
<svg viewBox="0 0 200 370" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <path id="sole" d="M100 90 C60 90 45 130 50 170 C54 200 70 215 72 245
      C74 275 62 300 70 325 C78 352 120 352 128 325 C136 300 126 275 128 245
      C130 215 160 200 160 160 C160 120 140 90 100 90 Z"/>
    <clipPath id="clip"><use href="#sole"/></clipPath>
  </defs>
  <g fill="none" stroke="#0076b5" stroke-linecap="round">
    <!-- chip pins around the edge -->
    <use href="#sole" stroke-width="9" stroke-dasharray="3 7"/>
    <!-- foot outline -->
    <use href="#sole" stroke-width="3"/>
    <!-- toes as small chips -->
    <rect x="109" y="50" width="32" height="32" rx="6" stroke-width="3"/>
    <rect x="82" y="44" width="22" height="22" rx="4" stroke-width="3"/>
    <rect x="62" y="52" width="18" height="18" rx="4" stroke-width="3"/>
    <rect x="46" y="66" width="15" height="15" rx="3" stroke-width="3"/>
    <rect x="35" y="86" width="13" height="13" rx="3"/>
    <!-- circuit traces inside the sole -->
    <g clip-path="url(#clip)" stroke-width="2.5">
      <path d="M70 110 H125 V135 H85 V160 H140"/>
      <path d="M60 180 H110 V205 H150"/>
      <path d="M80 225 H120 V250 H90 V275 H115"/>
      <path d="M85 295 H110 V320"/>
      <path d="M140 120 V190"/>
    </g>
  </g>
  <g fill="#0076b5">
    <circle cx="125" cy="135" r="4"/><circle cx="140" cy="160" r="4"/>
    <circle cx="150" cy="205" r="4"/><circle cx="115" cy="275" r="4"/>
    <circle cx="110" cy="320" r="4"/><circle cx="70" cy="110" r="4"/>
    <circle cx="60" cy="180" r="4"/><circle cx="80" cy="225" r="4"/>
  </g>
</svg>
"""
    st.markdown(
        f"<div class='hero'>{FOOTPRINT}<h1>Data Center Footprint</h1></div>",
        unsafe_allow_html=True
    )

    # -- Step 3: pitch and definition --
    st.markdown(
        "<div class='pitch'>Bringing transparency to the effects of AI data centers</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='definition'>AI is driving a boom in data centers, but there is a scare amount of "
        "public information about them. We are trying to bring more transparency to the effects of AI and declassifying misconceptions "
        "about data centers.</div>",
        unsafe_allow_html=True,
    )

    # -- Step 4: the map (data center counts by state) --
    # Source: datacentermap.com/usa (state counts; the site's table total is 5,292).
    COUNTS = {
        "AL": ("Alabama", 53), "AK": ("Alaska", 8), "AZ": ("Arizona", 218), "AR": ("Arkansas", 20),
        "CA": ("California", 301), "CO": ("Colorado", 66), "CT": ("Connecticut", 22),
        "DE": ("Delaware", 18), "DC": ("District of Columbia", 6), "FL": ("Florida", 110),
        "GA": ("Georgia", 313), "HI": ("Hawaii", 9), "ID": ("Idaho", 26), "IL": ("Illinois", 247),
        "IN": ("Indiana", 176), "IA": ("Iowa", 126), "KS": ("Kansas", 39), "KY": ("Kentucky", 59),
        "LA": ("Louisiana", 33), "ME": ("Maine", 11), "MD": ("Maryland", 50),
        "MA": ("Massachusetts", 42), "MI": ("Michigan", 83), "MN": ("Minnesota", 82),
        "MS": ("Mississippi", 34), "MO": ("Missouri", 99), "MT": ("Montana", 30),
        "NE": ("Nebraska", 38), "NV": ("Nevada", 86), "NH": ("New Hampshire", 10),
        "NJ": ("New Jersey", 64), "NM": ("New Mexico", 29), "NY": ("New York", 140),
        "NC": ("North Carolina", 132), "ND": ("North Dakota", 27), "OH": ("Ohio", 273),
        "OK": ("Oklahoma", 57), "OR": ("Oregon", 138), "PA": ("Pennsylvania", 224),
        "RI": ("Rhode Island", 7), "SC": ("South Carolina", 60), "SD": ("South Dakota", 10),
        "TN": ("Tennessee", 65), "TX": ("Texas", 616), "UT": ("Utah", 59), "VT": ("Vermont", 3),
        "VA": ("Virginia", 739), "WA": ("Washington", 123), "WV": ("West Virginia", 12),
        "WI": ("Wisconsin", 60), "WY": ("Wyoming", 37),
    }

    codes = list(COUNTS)
    names = [COUNTS[c][0] for c in codes]
    values = [COUNTS[c][1] for c in codes]

    # light blue = few data centers, dark blue = many
    BLUES = [
        [0.00, "#EAF4FB"], [0.04, "#CFE5F4"], [0.12, "#9CCBE9"],
        [0.30, "#4DA0D4"], [0.55, "#0076b5"], [1.00, "#0B3C5D"],
    ]

    fig = go.Figure(go.Choropleth(
        locations=codes,
        z=values,
        locationmode="USA-states",
        colorscale=BLUES,
        zmin=0,
        zmax=max(values),
        customdata=names,
        hovertemplate="<b>%{customdata}</b><br>%{z:,} data centers<extra></extra>",
        marker_line_color="#FFFFFF",
        marker_line_width=0.8,
        colorbar=dict(
            title="Data centers",
            thickness=12,
            len=0.7,
            outlinewidth=0,
            tickfont=dict(color="#4A5666"),
            title_font=dict(color="#4A5666")
        ),
    ))

    fig.update_layout(
        geo=dict(
            scope="usa",
            projection_type="albers usa",
            showlakes=False,
            bgcolor="#FFFFFF",
            landcolor="#F3F5F7"
        ),
        paper_bgcolor="#FFFFFF",
        margin=dict(l=0, r=0, t=0, b=0),
        height=520,
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#0076b5",
            font=dict(color="#0B3C5D", size=14)
        ),
    )

    st.markdown(
        "<div class='map-title'>Data Centers by State</div>",
        unsafe_allow_html=True
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False}
    )

    st.caption("Source: datacentermap.com/usa. Hover over a state to see its number of data centers.")


# -- Step 5: Navigation in presentation order --

pg = st.navigation([
    st.Page(home,
            title="Home",
            default=True),

    st.Page("pages/Water_Consumption_Comparison.py",
            title="Water Consumption Comparison"),

    st.Page("pages/Demographics_Race.py",
            title="Demographics Race"),

    st.Page("pages/Demographics_Income.py",
            title="Demographics Income"),
    st.Page("pages/Employment_Impact.py",
            title="Employment Impact"),

    st.Page("pages/Tax_Exemption.py",
            title="Tax Exemption"),

    st.Page("pages/data_centers_and_crime.py",
            title="Data Centers and Crime")
])

pg.run()
