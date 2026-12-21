"""Streamlit display helpers for the sanctuary maps and site info."""
import streamlit as st

from utils import maps


def site_info(sanctuary_selection):
    info = maps.OS_dict[sanctuary_selection]
    st.subheader("Site Info")
    st.markdown(f'<p style="font-size:18px; font-family: Arial, sans-serif;">Permit Acreage: {info["permit"]} acres</p>', unsafe_allow_html=True)
    st.markdown(f'<p style="font-size:18px; font-family: Arial, sans-serif;">Developed Habitat: {info["developed"]} acres</p>', unsafe_allow_html=True)
    st.markdown(f'<p style="font-size:18px; font-family: Arial, sans-serif;">Year Established: {info["established"]}</p>', unsafe_allow_html=True)
    # st.markdown(f'<p style="font-size:18px; font-family: Arial, sans-serif;">Most Recent Addition: {info["recent"]}</p>', unsafe_allow_html=True)
    st.markdown(f'<p style="font-size:18px; font-family: Arial, sans-serif;">Total Aggregate Rock: {info["aggregate"]} tons</p>', unsafe_allow_html=True)


def display_map(sanctuary_selection, filtered_materials, height, width, filtered_permits=None):
    st.subheader(f"Map of {sanctuary_selection}")

    no_permits = filtered_permits is None or filtered_permits.empty
    if filtered_materials.empty and no_permits:
        st.warning("No map data available for the selected sanctuary.")
        return
    if filtered_materials.empty:
        st.info("No material polygons are available for this sanctuary yet; showing the permit boundary only.")

    fig = maps.material_map(
        filtered_materials, height=height, width=width, permits=filtered_permits
    )
    st.plotly_chart(fig, width="stretch")
