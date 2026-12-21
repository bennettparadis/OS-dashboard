"""Map figures and sanctuary metadata.

No Streamlit calls live here: each function takes data and returns a Plotly
figure, so it can be tested on its own. The Streamlit wrappers are in
utils/ui.py.
"""
import math

import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go

# Sanctuary dictionary with relevant information
OS_dict = {
    'Croatan Sound': {
        'permit': 7.7,
        'developed':7.7,
        'aggregate': '2,093',
        'established':1996,
        'recent':2013,
        'materials': ['Marl', 'Reef Ball', 'Shell'],
    },
    'Deep Bay': {
        'permit': 17.2,
        'developed':7.73,
        'aggregate': '1,749',
        'established':1996,
        'recent':2014,
        'materials':['Marl', 'Reef Ball', 'Shell'],
    },
    'West Bay': {
        'permit': 6.6,
        'developed':6.6,
        'aggregate': '2,329',
        'established':1996,
        'recent':2014,
        'materials':['Marl', 'Reef Ball', 'Shell'],
    },
    'Crab Hole': {
        'permit': 30.5,
        'developed':30.5,
        'aggregate': '36,489',
        'established':2003,
        'recent':2009,
        'materials':['Marl'],
    },
    'Middle Bay': {
        'permit': 4.6,
        'developed':4.6,
        'aggregate': '900',
        'established':2004,
        'recent':2004,
        'materials':['Marl'],
    },
    'Neuse River': {
        'permit': 11.2,
        'developed':11.2,
        'aggregate': '7,357',
        'established':2005,
        'recent':2008,
        'materials':['Marl'],
    },
    'West Bluff': {
        'permit': 29.42,
        'developed':10.0,
        'aggregate': '10,162',
        'established':2005,
        'recent':2013,
        'materials':['Marl', 'Reef Ball'],
    },
    'Gibbs Shoal': {
        'permit': 54.7,
        'developed':54.7,
        'aggregate': '22,447',
        'established':2009,
        'recent':2013,
        'materials':['Marl', 'Reef Ball'],
    },
    'Long Shoal': {
        'permit': 10.0,
        'developed':6.8,
        'aggregate': 'N/A (1,035 Reef Balls)',
        'established':2013,
        'recent':2013,
        'materials':['Reef Ball'],
    },
    'Raccoon Island': {
        'permit': 10.0,
        'developed':10.0,
        'aggregate': '1,824',
        'established':2013,
        'recent':2016,
        'materials':['Crushed Concrete', 'Consolidated Concrete', 'Reef Ball'],
    },
    'Pea Island': {
        'permit': 46.4,
        'developed':33.9,
        'aggregate': '3,420',
        'established':2015,
        'recent':2015,
        'materials':['Crushed Concrete', 'Consolidated Concrete', 'Reef Ball'],
    },
    'Little Creek': {
        'permit': 20.7,
        'developed':20.7,
        'aggregate': '5,700',
        'established':2016,
        'recent':2016,
        'materials':['Crushed Concrete', 'Consolidated Concrete', 'Reef Ball', 'Granite', 'Marl', 'Basalt'],
    },
    'Swan Island': {
        'permit': 80.3,
        'developed':62.6,
        'aggregate': '55,000',
        'established':2017,
        'recent':2021,
        'materials':['Granite', 'Marl'],
    },
    'Cedar Island': {
        'permit': 75.0,
        'developed':70.3,
        'aggregate': '51,800',
        'established':2021,
        'recent':2023,
        'materials':['Crushed Concrete', 'Marl'],
    },
    'Maw Point': {
        'permit': 126.7,
        'developed':96.4,
        'aggregate': '93,000',
        'established':2024,
        'recent':2026,
        'materials':['Marl'],
    },
    'Brant Island': {
        'permit': 99.3,
        'developed':49.3,
        'aggregate': '46,500',
        'established':2024,
        'recent':2026,
        'materials':['Granite', 'Marl'],
    },
     'Gull Shoal': {
        'permit': 158.4,
        'developed':42.0,
        'aggregate': '36,000',
        'established':2022,
        'recent':2023,
        'materials':['Granite'],
    }

}

# Material colors used on the material maps. These are the colors the maps
# have always shown (previously derived from the order materials appear in
# the densities CSV); fixed here so new data can't reshuffle them.
MATERIAL_COLORS = {
    'Marl': '#636EFA',
    'Granite': '#EF553B',
    'Basalt': '#00CC96',
    'Crushed Concrete': '#AB63FA',
    'Shell': '#FFA15A',
    'Consolidated Concrete': '#19D3F3',
    'Reef Ball': '#FF6692',
}
transparency_value = 0.7

# Permit boundary styling: a bright outline that reads on satellite imagery,
# with a faint fill so the boundary area is visible without hiding materials.
PERMIT_LINE_COLOR = '#FFFF00'
PERMIT_LINE_WIDTH = 2
PERMIT_FILL = 'rgba(255, 255, 0, 0.08)'

# Shapefile column -> label shown on hover
HOVER_LABELS = {
    "REEF_SITE": "Site Number",
    "OS_Site": "OS Name",
    "Material": "Material",
    "DeployYear": "Deployment Year",
    "DeployMont": "Deployment Month",
    "AREA_SQFT": "Area (sqft)",
    "Latitude": "Latitude",
    "Longitude": "Longitude",
}

# MapLibre renders 512 px tiles: the whole world is 512 * 2**zoom px wide.
_TILE_SIZE = 512
_MAX_ZOOM = 20.0


def _mercator_y(lat: float) -> float:
    lat = math.radians(max(min(lat, 85.0), -85.0))
    return math.log(math.tan(math.pi / 4 + lat / 2))


def view_from_bounds(bounds, width: int, height: int, padding: float = 0.1):
    """Center and zoom that fit lon/lat bounds into a width x height map.

    ``bounds`` is (min_lon, min_lat, max_lon, max_lat). ``padding`` is the
    fraction of the map left empty around the data.
    """
    min_lon, min_lat, max_lon, max_lat = bounds
    center = {"lat": (min_lat + max_lat) / 2, "lon": (min_lon + max_lon) / 2}

    usable = 1 - 2 * padding
    lon_span = max_lon - min_lon
    y_span = _mercator_y(max_lat) - _mercator_y(min_lat)
    zooms = [_MAX_ZOOM]
    if lon_span > 0:
        zooms.append(math.log2(width * usable * 360 / (_TILE_SIZE * lon_span)))
    if y_span > 0:
        zooms.append(math.log2(height * usable * 2 * math.pi / (_TILE_SIZE * y_span)))
    return center, round(min(zooms), 2)


def _to_wgs84(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
        return gdf.to_crs(epsg=4326)
    return gdf


def permit_boundary_trace(permits: gpd.GeoDataFrame) -> go.Choroplethmap:
    """Outline of the permit boundary polygons, with a faint fill.

    The trace ignores the cursor (``hoverinfo='skip'``) so it never takes a
    hover or click meant for a material polygon; the permit acreage is shown
    in the site info panel instead.
    """
    permits = _to_wgs84(permits).reset_index(drop=True)
    return go.Choroplethmap(
        geojson=permits.__geo_interface__,
        locations=[str(i) for i in permits.index],
        featureidkey="id",
        z=[0] * len(permits),
        colorscale=[[0, PERMIT_FILL], [1, PERMIT_FILL]],
        showscale=False,
        marker=dict(line=dict(color=PERMIT_LINE_COLOR, width=PERMIT_LINE_WIDTH)),
        name="Permit Boundary",
        showlegend=True,
        hoverinfo="skip",
    )


def material_map(
    materials: gpd.GeoDataFrame,
    height: int = 600,
    width: int = 600,
    permits: gpd.GeoDataFrame | None = None,
) -> go.Figure:
    """Choropleth of reef material polygons for one sanctuary.

    ``materials`` holds the polygons to draw (already filtered to one
    sanctuary; may be empty if a permit boundary is given). ``permits``, if
    given, holds that sanctuary's permit boundary; it is drawn beneath the
    materials so they stay clickable. ``width``/
    ``height`` are used to fit the zoom to the data; the figure is drawn at
    ``height`` and stretched to its container's width.
    """
    has_permits = permits is not None and not permits.empty
    if materials.empty and not has_permits:
        raise ValueError("No material or permit polygons to map")
    materials = _to_wgs84(materials)

    # Fit the view to the permit boundary too, since it can extend well
    # beyond the developed area.
    layers = [materials] if not materials.empty else []
    if has_permits:
        layers.append(_to_wgs84(permits))
    all_bounds = [g.total_bounds for g in layers]
    bounds = [min(b[0] for b in all_bounds), min(b[1] for b in all_bounds),
              max(b[2] for b in all_bounds), max(b[3] for b in all_bounds)]

    materials = materials.rename(columns=HOVER_LABELS)
    center, zoom = view_from_bounds(bounds, width, height)

    if materials.empty:
        # Permit boundary only (e.g. a site with no material survey yet).
        fig = go.Figure()
        fig.update_layout(
            map=dict(style="satellite", center=center, zoom=zoom),
            height=height,
            width=width,
        )
    else:
        fig = px.choropleth_map(
            materials,
            geojson=materials.__geo_interface__,
            locations=materials.index,
            color="Material",
            color_discrete_map=MATERIAL_COLORS,
            map_style="satellite",
            center=center,
            zoom=zoom,
            opacity=transparency_value,
            height=height,
            width=width,
            hover_data=list(HOVER_LABELS.values()),
        )

    fig.update_layout(
        legend=dict(
            title=dict(
                text='Material',
                font=dict(color='black', size=16)
            ),
            font=dict(color='black', size=16),  # Update font size for legend text
            orientation="v",  # Keep legend orientation vertical
            yanchor="top",  # Anchor legend to the top
            y=0.99,  # Position legend near the top
            xanchor="left",  # Anchor legend to the left
            x=0.01,  # Position legend near the left
            bgcolor='rgba(255, 255, 255, 0.6)'  # Semi-transparent background
        ),
        margin=dict(l=0, r=0, t=0, b=0)  # Remove margins to better fit the map
    )

    fig.update_traces(
        hoverlabel=dict(bgcolor='white', font=dict(color='black', size=14))
    )

    if has_permits:
        # Traces are drawn in order, so putting the permit trace first
        # places it underneath every material layer.
        fig.add_trace(permit_boundary_trace(permits))
        fig.data = (fig.data[-1], *fig.data[:-1])
    return fig
