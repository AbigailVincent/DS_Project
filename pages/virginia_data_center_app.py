"""Streamlit dashboard. Run: streamlit run virginia_data_center_app.py"""
from pathlib import Path
import json
import io
import zipfile
import tempfile
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import requests
import geopandas as gpd

ROOT = Path(__file__).resolve().parent
SCORE = 'Safety Score (out of 100)'
BLUE = '#175aa8'
NAVY = '#12345b'
BOUNDARY_URL = 'https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip'
st.set_page_config(page_title='Virginia | Data centers and safety', layout='wide')
st.markdown('''<style>.stApp {background:#ffffff;color:#12345b} [data-testid="stSidebar"] {background:#eaf3ff;color:#12345b} h1,h2,h3 {color:#12345b !important} [data-testid="stMetricValue"] {color:#175aa8} </style>''', unsafe_allow_html=True)

@st.cache_data
def load_data():
    safety = pd.read_csv(ROOT / 'raw_data / virginia_county_safety_scores.csv')
    projects = pd.read_csv(ROOT / 'raw_data / _data_centers_clean.csv')
    # Source uses short county labels; preserve independent cities separately.
    cities = {'Manassas City':'Manassas city','Harrisonburg City':'Harrisonburg city',
              'Norfolk':'Norfolk city','Portsmouth (city)':'Portsmouth city',
              'Fredericksburg':'Fredericksburg city'}
    projects['Jurisdiction'] = projects['county'].str.strip().map(cities).fillna(projects['county'].str.strip() + ' County')
    for c in ['latitude','longitude']:
        projects[c] = pd.to_numeric(projects[c],errors='coerce')
    return safety, projects

@st.cache_data(show_spinner='Loading Virginia county boundaries...')
def boundaries():
    local = ROOT / 'virginia_counties.geojson'
    if local.exists():
        g = gpd.read_file(local)
    else:
        response = requests.get(BOUNDARY_URL, timeout=90)
        response.raise_for_status()
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                z.extractall(tmp)
            g = gpd.read_file(next(Path(tmp).glob('*.shp')))
    g = g[g['STATEFP'].astype(str).str.zfill(2).eq('51')].copy().to_crs(4326)
    g['Jurisdiction'] = g['NAMELSAD'].astype(str)
    if len(g) != 133 or g['Jurisdiction'].duplicated().any():
        raise ValueError('Expected 133 unique Virginia county equivalents.')
    return g[['Jurisdiction','geometry']]


def style(fig, height=520):
    fig.update_layout(template='plotly_white',paper_bgcolor='white',plot_bgcolor='white',
                      font=dict(color=NAVY),height=height,margin=dict(l=35,r=35,t=35,b=45),
                      legend=dict(orientation='h',y=-0.15))
    return fig


def scatter(data, log_x=False):
    d = data.dropna(subset=[SCORE]).copy()
    x = d['Project count'].to_numpy(dtype=float)
    y = d[SCORE].to_numpy(dtype=float)
    # log1p retains jurisdictions with no facilities.
    xx = np.log10(1+x) if log_x else x
    fig = go.Figure(go.Scatter(x=xx,y=y,mode='markers',name='Jurisdictions',
        customdata=np.column_stack([d['Jurisdiction'],x.astype(int)]),
        marker=dict(color=BLUE,size=10,opacity=.72,line=dict(color='white',width=1)),
        hovertemplate='%{customdata[0]}<br>Projects: %{customdata[1]}<br>Safety: %{y:.0f}/100<extra></extra>'))
    if len(d)>1 and np.ptp(xx)>0:
        m,b = np.polyfit(xx,y,1)
        ends = np.array([xx.min(),xx.max()])
        fig.add_trace(go.Scatter(x=ends,y=m*ends+b,mode='lines',name='Linear trend',line=dict(color=NAVY,dash='dash',width=2),hoverinfo='skip'))
    fig.update_xaxes(title='log10(1 + project count)' if log_x else 'Data center project count',gridcolor='#e1edf9',rangemode='tozero')
    fig.update_yaxes(title='Safety score (higher is more favorable)',range=[0,100],gridcolor='#e1edf9')
    return style(fig)


def map_figure(data, projects, shapes):
    geo = json.loads(shapes.to_json())
    d = data.dropna(subset=[SCORE]); missing = data[data[SCORE].isna()]
    fig = go.Figure()
    if not missing.empty:
        fig.add_trace(go.Choropleth(geojson=geo,featureidkey='properties.Jurisdiction',locations=missing.Jurisdiction,
            z=[0]*len(missing),colorscale=[[0,'#d1d5db'],[1,'#d1d5db']],showscale=False,
            marker_line_color='white',marker_line_width=.7,hovertemplate='%{location}<br>Safety score unavailable<extra></extra>'))
    fig.add_trace(go.Choropleth(geojson=geo,featureidkey='properties.Jurisdiction',locations=d.Jurisdiction,z=d[SCORE],
        zmin=0,zmax=100,colorscale=[[0,'#b91c1c'],[.25,'#ef6548'],[.5,'#fff0a3'],[.75,'#78bd75'],[1,'#087b3d']],
        colorbar=dict(title='Safety / 100',tickvals=[0,25,50,75,100]),marker_line_color='white',marker_line_width=.7,
        customdata=d[['Project count']].to_numpy(),hovertemplate='%{location}<br>Safety: %{z:.0f}/100<br>Projects: %{customdata[0]}<extra></extra>'))
    p = projects.dropna(subset=['latitude','longitude'])
    fig.add_trace(go.Scattergeo(lat=p.latitude,lon=p.longitude,mode='markers',name='Data center projects',
        marker=dict(color='black',size=5,opacity=.85),customdata=p[['project_name','Jurisdiction','status']].to_numpy(),
        hovertemplate='%{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>'))
    fig.update_geos(fitbounds='locations',visible=False,projection_type='mercator',bgcolor='#eaf3ff')
    return style(fig,650)

st.title('Virginia data centers and safety')
st.caption('Exploratory analysis of county and independent city safety scores and data center project locations.')
try:
    safety, projects = load_data()
except Exception as exc:
    st.error(f'Could not read the two CSV files: {exc}'); st.stop()

# Boundary lookup also corrects ambiguous source labels when coordinates are available.
shapes = None
try:
    shapes = boundaries()
    if set(shapes.Jurisdiction) != set(safety.Jurisdiction):
        raise ValueError('Boundary names do not match the safety CSV.')
    valid = projects.latitude.notna() & projects.longitude.notna()
    pts = gpd.GeoDataFrame(projects.loc[valid, []],geometry=gpd.points_from_xy(projects.loc[valid,'longitude'],projects.loc[valid,'latitude']),crs=4326)
    joined = gpd.sjoin(pts,shapes,how='left',predicate='within')
    matched = joined[~joined.index.duplicated(keep=False)].Jurisdiction.dropna()
    corrections = int((projects.loc[matched.index,'Jurisdiction'] != matched).sum())
    projects.loc[matched.index,'Jurisdiction'] = matched
    st.caption(f'Geographic validation: {len(matched)} records matched to boundary polygons; {corrections} source labels adjusted. Other records retain source county labels.')
except Exception as exc:
    shapes = None
    st.warning(f'County boundaries unavailable. Scatter plot uses source county labels; map requires internet access or a local boundary file. Details: {exc}')

st.sidebar.header('Project filters')
statuses = st.sidebar.multiselect('Project status',sorted(projects.status.unique()),default=['Operating'])
log_x = st.sidebar.checkbox('Compress scatter plot count axis (log scale)',value=False)
selected = projects[projects.status.isin(statuses)].copy()
unknown = selected[~selected.Jurisdiction.isin(safety.Jurisdiction)]
selected = selected[selected.Jurisdiction.isin(safety.Jurisdiction)]
counts = selected.groupby('Jurisdiction').size().rename('Project count')
data = safety.merge(counts,on='Jurisdiction',how='left')
data['Project count'] = data['Project count'].fillna(0).astype(int)
scored = data.dropna(subset=[SCORE])
r = scored['Project count'].corr(scored[SCORE]) if scored['Project count'].nunique()>1 else np.nan
rho = scored['Project count'].rank().corr(scored[SCORE].rank()) if scored['Project count'].nunique()>1 else np.nan
cols = st.columns(4)
cols[0].metric('Selected projects',len(selected))
cols[1].metric('Jurisdictions with scores',len(scored))
cols[2].metric('Pearson correlation',f'{r:.3f}' if pd.notna(r) else 'Undefined')
cols[3].metric('Spearman correlation',f'{rho:.3f}' if pd.notna(rho) else 'Undefined')
st.caption(f'{len(unknown)} unmatched project records excluded. {selected.latitude.isna().sum()} selected projects lack coordinates and count in the scatter plot but not on the map.')
st.subheader('Project count versus safety score')
st.plotly_chart(scatter(data,log_x),use_container_width=True,theme=None)
st.caption('Each dot represents a jurisdiction, including those with zero selected projects. Missing safety scores are excluded. Correlation metrics use raw project counts; the optional log axis only changes the displayed regression.')
st.subheader('County safety map and project locations')
if shapes is not None:
    st.plotly_chart(map_figure(data,selected,shapes),use_container_width=True,theme=None)
    st.caption('Green = favorable safety score; red = unfavorable; gray = missing score; black dots = selected project coordinates. Overlapping locations may appear as one dot.')
else:
    st.info('To enable the map offline, place virginia_counties.geojson with STATEFP and NAMELSAD properties beside this script.')
st.subheader('Jurisdiction data')
st.dataframe(data.sort_values('Project count',ascending=False),hide_index=True,use_container_width=True)
st.download_button('Download filtered jurisdiction CSV',data.to_csv(index=False).encode('utf-8-sig'),'virginia_analysis.csv','text/csv')
with st.expander('Sources and interpretation'):
    st.write('Safety: CrimeByCounty Virginia CSV supplied by the user. Projects: supplied data center CSV. Boundaries: US Census Bureau 2024 cartographic boundaries.')
    st.write('Safety scores are composite measures, not violent crime rates. Each project row is counted once; multiple buildings may belong to one campus. Status and opening year may not align with the safety score reference period. County comparisons do not establish neighborhood effects or causation. Raw counts do not control for county area, population, or socioeconomic factors.')
