import streamlit as st
import pandas as pd
import pydeck as pdk
import geopandas as gpd

from utils import data

# Tab display
st.set_page_config(page_title="NC Oyster Sanctuary Data", page_icon=":oyster:", layout="wide")

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
# File paths come from utils/data.py, so this page always reads the same
# files as the rest of the app.
DENSITY_CSV = str(data.DENSITIES_CSV)
MATERIAL_SHP = str(data.MATERIAL_SHP)
BOUNDARY_SHP = str(data.PERMIT_SHP)

# Free CARTO basemap, no API key needed. Other options: "light", "dark".
# ("satellite" and any "mapbox://" style need a paid Mapbox token.)
MAP_STYLE = "road"

COLUMN_RADIUS_M = 8          # footprint of each bar, in meters
MAX_BAR_HEIGHT_M = 3000      # height of the tallest bar, in meters

# Light yellow -> orange -> dark red, for low -> high density
COLOR_STOPS = [(255, 237, 160), (253, 141, 60), (189, 0, 38)]

# Permit boundary outline, with a faint fill so the protected area shows
# without hiding the materials or density columns.
BOUNDARY_LINE_COLOR = [0, 90, 160, 230]
BOUNDARY_FILL_COLOR = [0, 90, 160, 25]

st.markdown(
    """
    <div style="text-align: center;">
        <p style="font-size:50px; font-weight: bold;">🌍Explore Pamlico Sound</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="text-align: center;">
        <p style="font-size:20px;">Welcome to North Carolina's Pamlico Sound -- home to 17 oyster sanctuaries spanning 789 acres of protected subtidal habitat. Every year NCDMF's Habitat & Enhancement dive team visits each sanctuary to collect oyster density estimates all around the reefs which are then used for further analysis and to quantify reef performance.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.info("""
    **Explore the map to see how oyster densities differ across Pamlico Sound. Zoom in to see where our dive team sampled along each sanctuary and the general layout of each site. Hold the right mouse button (or Ctrl + drag) to rotate and tilt the map. Hover over a column to see how many oysters were found at that point. Use the sidebar to pick a year, filter by density, or switch to a flat 2D view.**

    *Each column is one sample. Taller, darker columns mean more oysters per m².*
""")


# ---------------------------------------------------------------------------
# Data loading (cached so the shapefiles are only read once)
# ---------------------------------------------------------------------------
@st.cache_data
def load_densities(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.dropna(subset=["Latitude", "Longitude", "total"])
    return df


@st.cache_data
def load_material_geojson(path: str) -> dict:
    material = gpd.read_file(path).to_crs(epsg=4326)
    return material.__geo_interface__


@st.cache_data
def load_boundary_geojson(path: str) -> dict:
    boundaries = gpd.read_file(path).to_crs(epsg=4326)
    return boundaries.__geo_interface__


@st.cache_data
def load_sanctuary_labels(path: str) -> pd.DataFrame:
    boundaries = gpd.read_file(path)
    # Compute centroids in a projected (meter-based) CRS, then convert to
    # lat/lon. Taking centroids directly in lat/lon, or in a projected CRS
    # without converting, puts the labels in the wrong place.
    projected = boundaries.to_crs(boundaries.estimate_utm_crs())
    centroids = projected.geometry.centroid.to_crs(epsg=4326)
    return pd.DataFrame({
        "OS_Name": boundaries["OS_Name"],
        "Latitude": centroids.y,
        "Longitude": centroids.x,
    })


def density_to_color(values: pd.Series, vmax: float) -> list:
    """Map densities to RGBA colors along COLOR_STOPS."""
    colors = []
    for v in values:
        t = 0.0 if vmax <= 0 else min(max(v / vmax, 0.0), 1.0)
        # Pick the two color stops t falls between, and blend them
        scaled = t * (len(COLOR_STOPS) - 1)
        i = min(int(scaled), len(COLOR_STOPS) - 2)
        frac = scaled - i
        c0, c1 = COLOR_STOPS[i], COLOR_STOPS[i + 1]
        rgb = [round(a + (b - a) * frac) for a, b in zip(c0, c1)]
        colors.append(rgb + [220])
    return colors


df = load_densities(DENSITY_CSV)
material_geojson = load_material_geojson(MATERIAL_SHP)
boundary_geojson = load_boundary_geojson(BOUNDARY_SHP)
label_data = load_sanctuary_labels(BOUNDARY_SHP)

# ---------------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------------
st.sidebar.subheader("Explore oyster densities across the Oyster Sanctuary Network")

years = sorted(df["Year"].unique())
year = st.sidebar.selectbox(
    "Select a year:",
    years,
    index=len(years) - 1,  # default to the most recent year in the data
    key="explore_year",
)

df_year = df[df["Year"] == year].copy()

overall_max = float(df["total"].max())
density_range = st.sidebar.slider(
    "Density range (oysters/m²):",
    min_value=0.0,
    max_value=overall_max,
    value=(0.0, overall_max),
    key="explore_density_range",
)

view_mode = st.sidebar.radio(
    "View:",
    ["3D columns", "2D circles"],
    key="explore_view_mode",
)

df_selection = df_year[df_year["total"].between(*density_range)].copy()

# Use one scale across all years so heights and colors can be compared
# from year to year.
elevation_scale = MAX_BAR_HEIGHT_M / overall_max if overall_max > 0 else 1
df_selection["color"] = density_to_color(df_selection["total"], overall_max)
df_selection["total_label"] = df_selection["total"].round(1)

st.sidebar.caption(f"Showing {len(df_selection):,} of {len(df_year):,} samples from {year}.")

# ---------------------------------------------------------------------------
# Map layers
# ---------------------------------------------------------------------------
text_layer = pdk.Layer(
    "TextLayer",
    data=label_data,
    get_position=["Longitude", "Latitude"],
    get_text="OS_Name",
    get_color=[0, 0, 0, 255],
    get_size=16,
    get_alignment_baseline="'top'",
)

# Not pickable, so hovering always reaches the density columns above it.
boundary_layer = pdk.Layer(
    "GeoJsonLayer",
    data=boundary_geojson,
    get_fill_color=BOUNDARY_FILL_COLOR,
    get_line_color=BOUNDARY_LINE_COLOR,
    line_width_min_pixels=2,
    pickable=False,
)

material_layer = pdk.Layer(
    "GeoJsonLayer",
    data=material_geojson,
    get_fill_color=[120, 120, 120, 120],
    get_line_color=[80, 80, 80, 200],
    line_width_min_pixels=1,
    pickable=False,
)

if view_mode == "3D columns":
    density_layer = pdk.Layer(
        "ColumnLayer",
        data=df_selection,
        get_position=["Longitude", "Latitude"],
        get_elevation="total",
        elevation_scale=elevation_scale,
        radius=COLUMN_RADIUS_M,
        disk_resolution=12,
        extruded=True,
        get_fill_color="color",
        pickable=True,
        auto_highlight=True,
    )
    pitch = 60
else:
    density_layer = pdk.Layer(
        "ScatterplotLayer",
        data=df_selection,
        get_position=["Longitude", "Latitude"],
        get_radius="total",
        radius_scale=30 / overall_max if overall_max > 0 else 1,
        radius_min_pixels=2,
        radius_max_pixels=30,
        get_fill_color="color",
        stroked=True,
        get_line_color=[60, 60, 60, 180],
        line_width_min_pixels=0.5,
        pickable=True,
        auto_highlight=True,
    )
    pitch = 0

tooltip = {
    "html": "<b>Oysters/m²:</b> {total_label}",
    "style": {"backgroundColor": "steelblue", "color": "white"},
}

deck = pdk.Deck(
    map_style=MAP_STYLE,
    initial_view_state=pdk.ViewState(
        latitude=35.05,
        longitude=-76.4,
        zoom=11.2,
        pitch=pitch,
    ),
    # Drawn in order: permit boundaries at the bottom, labels on top.
    layers=[boundary_layer, material_layer, density_layer, text_layer],
    tooltip=tooltip,
)

st.pydeck_chart(deck, height=700)

if df_selection.empty:
    st.warning("No samples match the current filters. Widen the density range or pick another year.")
