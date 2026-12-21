"""Data loading and validation for the Oyster Sanctuary dashboard.

Every data file path lives here. Pages call the cached ``load_*`` functions;
the ``clean_*`` functions hold the validation logic and take a DataFrame, so
they can be tested without touching the filesystem or Streamlit.
"""
import logging
from pathlib import Path

import geopandas as gpd
import pandas as pd
import streamlit as st

log = logging.getLogger(__name__)

# --- File paths -------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DENSITIES_CSV = DATA_DIR / "2019-2026_oyster_densities.csv"
EXTRACTIONS_CSV = DATA_DIR / "OSdata_extractions2026.csv"
MATERIAL_SHP = DATA_DIR / "OS_material_storymap.shp"
PERMIT_SHP = DATA_DIR / "permit_boundaries.shp"

# --- Schema -----------------------------------------------------------------
# Old column name -> new column name. Empty because the 2026 files kept every
# column name the app uses; add entries here if a future file renames one.
COLUMN_RENAMES: dict[str, str] = {}

# Material names are standardized to the singular form used in the CSVs.
MATERIAL_RENAMES = {"Reef Balls": "Reef Ball"}

DENSITY_COLUMNS = [
    "Year", "OS_Name", "Material", "total", "legal", "sublegal", "spat",
    "non_spat", "Material_Age", "Latitude", "Longitude",
]
EXTRACTION_COLUMNS = ["Year", "OS_Name", "Material", "Site", "LVL"]
MATERIAL_COLUMNS = ["OS_Site", "Material", "geometry"]
PERMIT_COLUMNS = ["OS_Name", "Acreage", "geometry"]

WGS84 = "EPSG:4326"


def _require_columns(df: pd.DataFrame, required: list[str], name: str) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{name} is missing required columns: {missing}")


def _strip_names(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Trim whitespace (e.g. 'Neuse River ') so names match across files."""
    df[col] = df[col].str.strip()
    return df


def _standardize_materials(df: pd.DataFrame) -> pd.DataFrame:
    df["Material"] = df["Material"].str.strip().replace(MATERIAL_RENAMES)
    return df


def clean_densities(df: pd.DataFrame) -> pd.DataFrame:
    """Validate the per-sample density table.

    Coordinates must be numeric and within valid lat/lon ranges; rows that
    fail are dropped and the count is logged.
    """
    df = df.rename(columns=COLUMN_RENAMES)
    _require_columns(df, DENSITY_COLUMNS, "Densities CSV")
    df = _standardize_materials(_strip_names(df.copy(), "OS_Name"))

    for col in ["Latitude", "Longitude"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    valid = df["Latitude"].between(-90, 90) & df["Longitude"].between(-180, 180)
    dropped = int((~valid).sum())
    if dropped:
        log.warning("Densities CSV: dropped %d rows with missing or invalid coordinates", dropped)
    return df[valid].reset_index(drop=True)


def clean_extractions(df: pd.DataFrame) -> pd.DataFrame:
    """Validate the per-oyster measurement table.

    The file contains a repeated header row partway through; any row whose
    Year is not a number is dropped. LVL (shell length, mm) is made numeric.
    """
    df = df.rename(columns=COLUMN_RENAMES)
    _require_columns(df, EXTRACTION_COLUMNS, "Extractions CSV")
    df = df.copy()

    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    bad_year = df["Year"].isna()
    if bad_year.any():
        log.warning("Extractions CSV: dropped %d rows with a non-numeric Year", int(bad_year.sum()))
    df = df[~bad_year].copy()
    df["Year"] = df["Year"].astype(int)
    df["LVL"] = pd.to_numeric(df["LVL"], errors="coerce")
    df["Site"] = df["Site"].str.strip()

    df = _standardize_materials(_strip_names(df, "OS_Name"))
    return df.reset_index(drop=True)


def clean_materials(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Validate the reef material polygons and reproject them to WGS84."""
    _require_columns(gdf, MATERIAL_COLUMNS, "Material shapefile")
    gdf = _standardize_materials(_strip_names(gdf.copy(), "OS_Site"))
    if gdf.crs is None:
        raise ValueError("Material shapefile has no CRS")
    return gdf.to_crs(WGS84)


def clean_permit_boundaries(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Validate the sanctuary permit boundary polygons and reproject to WGS84."""
    _require_columns(gdf, PERMIT_COLUMNS, "Permit boundary shapefile")
    gdf = _strip_names(gdf.copy(), "OS_Name")
    if gdf.crs is None:
        raise ValueError("Permit boundary shapefile has no CRS")
    return gdf.to_crs(WGS84)


@st.cache_data
def load_densities() -> pd.DataFrame:
    return clean_densities(pd.read_csv(DENSITIES_CSV))


@st.cache_data
def load_extractions() -> pd.DataFrame:
    # Read as text: the embedded header row would otherwise give mixed types.
    return clean_extractions(pd.read_csv(EXTRACTIONS_CSV, dtype=str))


@st.cache_data
def load_materials() -> gpd.GeoDataFrame:
    return clean_materials(gpd.read_file(MATERIAL_SHP))


@st.cache_data
def load_permit_boundaries() -> gpd.GeoDataFrame:
    return clean_permit_boundaries(gpd.read_file(PERMIT_SHP))
