import streamlit as st
import pandas as pd
import plotly.express as px
from utils import text
from utils import data

# Load data
df = data.load_densities()
OSMaterial = data.load_materials()
OSBoundaries = data.load_permit_boundaries()

# PAGE SETUP
text.tab_display()
text.display_text("🌍Explore Pamlico Sound", font_size=50, font_weight='bold')
text.pages_font()
text.display_text("As of 2025, North Carolina has 17 oyster sanctuaries in Pamlico Sound, providing a total of 789 acres of protected subtidal habitat. Every year NCDMF's Habitat & Enhancement dive team visits each sanctuary to collect oyster data around the reefs. Explore the map to see how oyster densities differ across Pamlico Sound over the last few years.")

with st.expander("THIS PAGE IS UNDERGOING MAINTENANCE"):
    st.info("""
             **Please come back at another time to view an interactive map of the Pamlico Sound Oyster Sanctuary Network**

              
    """)





