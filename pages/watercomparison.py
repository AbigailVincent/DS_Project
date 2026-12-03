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
.flow { display: flex; align-items: center; justify-content: center; gap: 20px;
        flex-wrap: wrap; padding: 24px 12px; border: 1px solid #D5DAE3;
        border-radius: 6px; background: #F7F8FA; }
.block { text-align: center; min-width: 140px; }
.block img { height: 100px; }
.block .num { font-family: 'Source Serif 4', serif; font-size: 2.4rem;
              font-weight: 700; color: #1F2A44; line-height: 1.1; margin-top: 6px; }
.block .lbl { color: #1F2A44; font-size: 0.95rem; }
.block .gal { color: #5B6475; font-size: 0.8rem; margin-top: 2px; }
.arrow { text-align: center; color: #8A93A6; }
.arrow .sym { font-size: 2.6rem; line-height: 1; }
.arrow .txt { font-size: 0.75rem; max-width: 90px; }
.total { text-align: center; color: #5B6475; margin-top: 10px; }
</style>
""", unsafe_allow_html=True)

# -- Step 2: the numbers (all converted to gallons per
