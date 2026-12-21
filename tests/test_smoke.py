"""Smoke tests: the data loads, every map builds, and every page runs."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from utils import data, maps

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / "Main.py"] + sorted(
    p for p in (ROOT / "pages").glob("*.py") if p.name != "__init__.py"
)


# --- Data -------------------------------------------------------------------

def test_load_densities():
    df = data.load_densities()
    assert not df.empty
    assert set(data.DENSITY_COLUMNS) <= set(df.columns)
    assert 2026 in df["Year"].unique()
    assert df["Latitude"].between(-90, 90).all()
    assert df["Longitude"].between(-180, 180).all()


def test_load_extractions():
    df = data.load_extractions()
    assert not df.empty
    assert set(data.EXTRACTION_COLUMNS) <= set(df.columns)
    assert pd.api.types.is_integer_dtype(df["Year"])
    assert pd.api.types.is_numeric_dtype(df["LVL"])
    assert 2026 in df["Year"].unique()
    assert not df["OS_Name"].str.endswith(" ").any()


def test_load_materials():
    gdf = data.load_materials()
    assert gdf.crs.to_epsg() == 4326
    assert "Reef Balls" not in set(gdf["Material"])
    assert set(gdf["Material"]) <= set(maps.MATERIAL_COLORS)


def test_clean_densities_drops_bad_coordinates():
    df = pd.DataFrame({c: [1, 1, 1] for c in data.DENSITY_COLUMNS})
    df["OS_Name"] = ["A", "B ", "C"]
    df["Material"] = ["Marl", "Reef Balls", "Marl"]
    df["Latitude"] = [35.2, None, 35.3]
    df["Longitude"] = [-76.1, -76.2, -12005.3]
    out = data.clean_densities(df)
    assert len(out) == 1
    assert out.loc[0, "OS_Name"] == "A"


def test_clean_extractions_drops_embedded_header():
    df = pd.DataFrame({
        "Year": ["2025", "Year", "2026"],
        "OS_Name": ["Neuse River ", "OS_Name", "Swan Island"],
        "Material": ["Marl", "Material", "Reef Balls"],
        "Site": ["1", "Site", "2"],
        "LVL": ["40", "SH_mm", None],
    })
    out = data.clean_extractions(df)
    assert out["Year"].tolist() == [2025, 2026]
    assert out["OS_Name"].tolist() == ["Neuse River", "Swan Island"]
    assert out["Material"].tolist() == ["Marl", "Reef Ball"]


def test_missing_column_raises():
    with pytest.raises(ValueError, match="missing required columns"):
        data.clean_densities(pd.DataFrame({"Year": [2026]}))


# --- Maps -------------------------------------------------------------------

@pytest.mark.parametrize("sanctuary", sorted(maps.OS_dict))
def test_material_map_builds(sanctuary):
    gdf = data.load_materials()
    subset = gdf[gdf["OS_Site"] == sanctuary]
    if subset.empty:
        pytest.skip(f"No polygons for {sanctuary} in the material shapefile")
    fig = maps.material_map(subset, height=600, width=600)

    assert {t.type for t in fig.data} == {"choroplethmap"}
    assert fig.layout.map.style == "satellite"
    min_lon, min_lat, max_lon, max_lat = subset.total_bounds
    assert min_lat <= fig.layout.map.center.lat <= max_lat
    assert min_lon <= fig.layout.map.center.lon <= max_lon
    assert 10 < fig.layout.map.zoom <= 20


def test_load_permit_boundaries():
    gdf = data.load_permit_boundaries()
    assert gdf.crs.to_epsg() == 4326
    assert set(data.PERMIT_COLUMNS) <= set(gdf.columns)
    assert set(gdf["OS_Name"]) == set(maps.OS_dict)


@pytest.mark.parametrize("sanctuary", sorted(maps.OS_dict))
def test_material_map_draws_permit_beneath_materials(sanctuary):
    materials = data.load_materials()
    permits = data.load_permit_boundaries()
    subset = materials[materials["OS_Site"] == sanctuary]
    permit = permits[permits["OS_Name"] == sanctuary]
    fig = maps.material_map(subset, height=600, width=600, permits=permit)

    # The permit layer is the first (lowest) trace and never takes the hover.
    assert fig.data[0].name == "Permit Boundary"
    assert fig.data[0].hoverinfo == "skip"
    assert all(t.name != "Permit Boundary" for t in fig.data[1:])
    min_lon, min_lat, max_lon, max_lat = permit.total_bounds
    assert min_lat <= fig.layout.map.center.lat <= max_lat
    assert min_lon <= fig.layout.map.center.lon <= max_lon


def test_material_map_rejects_empty():
    with pytest.raises(ValueError):
        maps.material_map(data.load_materials().iloc[0:0])
    with pytest.raises(ValueError):
        maps.material_map(
            data.load_materials().iloc[0:0],
            permits=data.load_permit_boundaries().iloc[0:0],
        )


def test_view_from_bounds_zooms_out_for_larger_area():
    _, small = maps.view_from_bounds((-76.01, 35.0, -76.0, 35.01), 600, 600)
    _, large = maps.view_from_bounds((-76.1, 35.0, -76.0, 35.1), 600, 600)
    assert large < small


# --- Pages ------------------------------------------------------------------

@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem.encode("ascii", "ignore").decode())
def test_page_runs(page):
    at = AppTest.from_file(str(page), default_timeout=120).run()
    assert not at.exception, [e.message for e in at.exception]
