"""Run with: streamlit run virginia_data_center_app.py"""
from pathlib import Path
import io
import json
import tempfile
import zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
import plotly.graph_objects as go
import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
SCORE = 'Safety Score (out of 100)'
BLUE, NAVY = '#175aa8', '#12345b'
BOUNDARY_URL = 'https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip'
st.set_page_config(page_title='Virginia | Data centers and safety', layout='wide')
st.markdown('''<style>.stApp {background:#ffffff;color:#12345b} h1,h2,h3 {color:#12345b !important} [data-testid="stMetricValue"] {color:#175aa8} [data-testid="stMarkdownContainer"] p {color:#12345b}</style>''', unsafe_allow_html=True)

def locate(name):
    for folder in (ROOT / 'raw_data', ROOT):
        path = folder / name
        if path.is_file():
            return path
    raise FileNotFoundError(f'{name} was not found in {ROOT / "raw_data"} or {ROOT}')

@st.cache_data
def load_data():
    safety = pd.read_csv(locate('virginia_county_safety_scores.csv'))
    projects = pd.read_csv(locate('_data_centers_clean.csv'))
    safety[SCORE] = pd.to_numeric(safety[SCORE], errors='coerce')
    cities = {'Manassas City':'Manassas city', 'Harrisonburg City':'Harrisonburg city', 'Norfolk':'Norfolk city', 'Portsmouth (city)':'Portsmouth city', 'Fredericksburg':'Fredericksburg city'}
    labels = projects['county'].str.strip()
    projects['Jurisdiction'] = labels.map(cities).fillna(labels + ' County')
    for c in ['latitude','longitude']:
        projects[c] = pd.to_numeric(projects[c], errors='coerce')
    return safety, projects

@st.cache_data(show_spinner='Loading Virginia county boundaries...')
def boundaries():
    local = next((p for p in [ROOT/'raw_data'/'virginia_counties.geojson', ROOT/'virginia_counties.geojson'] if p.is_file()), None)
    if local is not None:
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
    if len(g) != 133 or g.Jurisdiction.duplicated().any():
        raise ValueError('Expected 133 unique Virginia jurisdictions.')
    return g[['Jurisdiction','geometry']]

def style(fig, height=520):
    fig.update_layout(template='plotly_white', paper_bgcolor='white', plot_bgcolor='white', font=dict(color=NAVY), height=height, margin=dict(l=35,r=35,t=35,b=65), legend=dict(orientation='h',y=-.18))
    return fig

def scatter(d, log_x):
    x = d['Project count'].to_numpy(dtype=float)
    y = d[SCORE].to_numpy(dtype=float)
    xx = np.log10(1+x) if log_x else x
    fig = go.Figure(go.Scatter(x=xx,y=y,mode='markers',name='Jurisdictions',customdata=d[['Jurisdiction','Project count']].to_numpy(),marker=dict(color=BLUE,size=10,opacity=.75,line=dict(color='white',width=1)),hovertemplate='%{customdata[0]}<br>Projects: %{customdata[1]}<br>Safety: %{y:.0f}/100<extra></extra>'))
    if len(d)>1 and np.ptp(xx)>0:
        m,b = np.polyfit(xx,y,1)
        ends = np.array([xx.min(),xx.max()])
        fig.add_trace(go.Scatter(x=ends,y=m*ends+b,mode='lines',name='Linear trend',line=dict(color=NAVY,dash='dash',width=2),hoverinfo='skip'))
    fig.update_xaxes(title='log10(1 + project count)' if log_x else 'Data center project count',gridcolor='#e1edf9',rangemode='tozero')
    fig.update_yaxes(title='Safety score (higher is more favorable)',range=[0,100],gridcolor='#e1edf9')
    return style(fig)

def map_figure(data, points, shapes):
    geo = json.loads(shapes.to_json())
    d = data.dropna(subset=[SCORE]); missing = data[data[SCORE].isna()]
    fig = go.Figure()
    if not missing.empty:
        fig.add_trace(go.Choropleth(geojson=geo,featureidkey='properties.Jurisdiction',locations=missing.Jurisdiction,z=[0]*len(missing),colorscale=[[0,'#d1d5db'],[1,'#d1d5db']],showscale=False,marker_line_color='white',marker_line_width=.7,hovertemplate='%{location}<br>Safety score unavailable<extra></extra>'))
    fig.add_trace(go.Choropleth(geojson=geo,featureidkey='properties.Jurisdiction',locations=d.Jurisdiction,z=d[SCORE],zmin=0,zmax=100,colorscale=[[0,'#b91c1c'],[.25,'#ef6548'],[.5,'#fff0a3'],[.75,'#78bd75'],[1,'#087b3d']],colorbar=dict(title='Safety / 100',tickvals=[0,25,50,75,100]),marker_line_color='white',marker_line_width=.7,customdata=d[['Project count']].to_numpy(),hovertemplate='%{location}<br>Safety: %{z:.0f}/100<br>Projects: %{customdata[0]}<extra></extra>'))
    fig.add_trace(go.Scattergeo(lat=points.latitude,lon=points.longitude,mode='markers',name='Data center projects',marker=dict(color='black',size=5,opacity=.85),customdata=points[['project_name','Jurisdiction','status']].to_numpy(),hovertemplate='%{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>'))
    fig.update_geos(fitbounds='locations',visible=False,projection_type='mercator',bgcolor='#eaf3ff')
    return style(fig,650)

st.title('Virginia data centers and safety')
st.caption('Exploratory analysis of county and independent city safety scores and data center project locations.')
try:
    safety, projects = load_data()
except Exception as exc:
    st.error(f'Could not read the two CSV files: {exc}'); st.stop()
shapes = None
try:
    shapes = boundaries()
    if set(shapes.Jurisdiction) != set(safety.Jurisdiction):
        raise ValueError('Boundary names do not match the safety CSV.')
    valid = projects.latitude.between(-90,90) & projects.longitude.between(-180,180)
    pts = gpd.GeoDataFrame(projects.loc[valid, []],geometry=gpd.points_from_xy(projects.loc[valid,'longitude'],projects.loc[valid,'latitude']),crs=4326)
    joined = gpd.sjoin(pts,shapes,how='left',predicate='within')
    matched = joined[~joined.index.duplicated(keep=False)].Jurisdiction.dropna()
    corrections = int((projects.loc[matched.index,'Jurisdiction'] != matched).sum())
    projects.loc[matched.index,'Jurisdiction'] = matched
    st.caption(f'Geographic validation: {len(matched)} records matched to boundaries; {corrections} labels adjusted. Other records retain source labels.')
except Exception as exc:
    shapes = None
    st.warning(f'County boundaries unavailable. Scatter plot uses source county labels. Map requires internet access or a local boundary file. Details: {exc}')

st.subheader('Project count versus safety score')
left,right = st.columns([3,2])
with left:
    options = sorted(projects.status.dropna().unique())
    statuses = st.multiselect('Project status',options,default=['Operating'] if 'Operating' in options else options)
with right:
    log_x = st.checkbox('Compress scatter plot count axis (log scale)',value=False)
st.caption('Project status applies to both charts. The axis option applies only to the scatter plot.')
selected = projects[projects.status.isin(statuses)].copy()
unknown = selected[~selected.Jurisdiction.isin(safety.Jurisdiction)]
selected = selected[selected.Jurisdiction.isin(safety.Jurisdiction)]
counts = selected.groupby('Jurisdiction').size().rename('Project count')
data = safety.merge(counts,on='Jurisdiction',how='left')
data['Project count'] = data['Project count'].fillna(0).astype(int)
active = data[data['Project count']>0]
scored = active.dropna(subset=[SCORE])
points = selected[selected.latitude.between(-90,90) & selected.longitude.between(-180,180)]
def correlation(d, rank=False):
    x,y = d['Project count'],d[SCORE]
    if len(d)<2 or x.nunique()<2 or y.nunique()<2:
        return np.nan
    return x.rank().corr(y.rank()) if rank else x.corr(y)
r,rho = correlation(scored),correlation(scored,True)
cols = st.columns(4)
cols[0].metric('Selected projects',len(selected))
cols[1].metric('Jurisdictions plotted',len(scored))
cols[2].metric('Pearson correlation',f'{r:.3f}' if pd.notna(r) else 'Undefined')
cols[3].metric('Spearman correlation',f'{rho:.3f}' if pd.notna(rho) else 'Undefined')
if len(unknown):
    st.warning(f'{len(unknown)} unmatched project records excluded from both charts.')
if scored.empty:
    st.info('No jurisdictions with selected projects and available safety scores.')
else:
    st.plotly_chart(scatter(scored,log_x),use_container_width=True,theme=None)
if pd.isna(r):
    relation = 'A Pearson correlation cannot be calculated because there are too few observations or no variation in project counts or safety scores.'
else:
    magnitude = abs(r)
    strength = 'negligible' if magnitude<.1 else 'weak' if magnitude<.3 else 'moderate' if magnitude<.5 else 'strong'
    direction = 'positive' if r>0 else 'negative' if r<0 else 'zero'
    relation = f'The raw counts have a Pearson correlation of {r:+.3f}, indicating a {strength} {direction} linear association. '
    if pd.notna(rho):
        relation += f'The Spearman rank correlation is {rho:+.3f}. '
    if log_x:
        relation += 'The displayed trend uses transformed counts, but the reported coefficients use the original counts. '
st.markdown('**Scatter plot summary**')
st.write(f'The current filter includes {len(selected):,} project records across {len(active)} jurisdictions. The scatter plot represents {len(scored)} jurisdictions with at least one selected project and a valid safety score; {len(active)-len(scored)} with missing scores and all jurisdictions with zero selected projects are excluded. {relation} These results describe only jurisdictions with selected projects and cannot establish whether data centers cause changes in safety or violent crime.')

st.subheader('County safety map and project locations')
if shapes is not None:
    st.plotly_chart(map_figure(data,points,shapes),use_container_width=True,theme=None)
else:
    st.info('To enable the map offline, place virginia_counties.geojson with STATEFP and NAMELSAD properties in raw_data or beside this script.')
st.markdown('**Heat map summary**')
map_status = 'The map displays' if shapes is not None else 'When boundaries are available, the map will display'
summary = f'{map_status} all {len(data)} Virginia jurisdictions, including those without selected projects. Green represents favorable safety scores, red represents unfavorable scores, and gray identifies {data[SCORE].isna().sum()} jurisdictions without scores. Black markers represent {len(points):,} selected project records with valid coordinates; {len(selected)-len(points)} selected records have missing or invalid coordinates and cannot be plotted. Overlapping locations may appear as a single dot. '
if not active.empty:
    top = active.sort_values(['Project count','Jurisdiction'],ascending=[False,True]).iloc[0]
    summary += f'Among selected projects, {top.Jurisdiction} has the highest count ({top["Project count"]:,}). '
summary += 'The map shows geographic patterns in composite safety scores, not neighborhood violent crime rates; proximity alone does not establish a causal relationship.'
st.write(summary)
st.subheader('Jurisdiction data')
st.dataframe(data.sort_values('Project count',ascending=False),hide_index=True,use_container_width=True)
st.download_button('Download filtered jurisdiction CSV',data.to_csv(index=False).encode('utf-8-sig'),'virginia_analysis.csv','text/csv')
with st.expander('Sources and interpretation'):
    st.write('Safety: CrimeByCounty Virginia CSV. Projects: supplied data center CSV. Boundaries: US Census Bureau 2024 cartographic boundaries.')
    st.write('Safety scores are composite measures, not violent crime rates. Each project row is counted once; multiple buildings may belong to one campus. Status and opening year may not align with the safety score reference period. County comparisons do not establish neighborhood effects or causation. Counts do not control for county area, population, or socioeconomic factors. Excluding jurisdictions with zero projects changes the population being analyzed and prevents direct comparison with jurisdictions without data centers.')
