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

ROOT = Path(__file__).resolve().parent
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
