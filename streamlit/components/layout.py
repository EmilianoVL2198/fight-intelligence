"""Shared navigation and source labels."""

import streamlit as st

PAGES = (
    "Overview",
    "Fighter Explorer",
    "Fighter Comparison",
    "Rankings",
    "Events & Divisions",
    "Data Quality",
)


def navigation():
    st.sidebar.markdown(
        """<div class="fi-brand"><div class="fi-logo">FI</div>
        <div><strong>FIGHT<br>INTELLIGENCE</strong>
        <small>OCTAGON PRO / 01</small></div></div>
        <div class="fi-nav-label">DATA PLATFORM / NAVIGATION</div>""",
        unsafe_allow_html=True,
    )
    mode = st.sidebar.radio("Data source", ("DEMO", "SERVING"))
    page = st.sidebar.radio("Navigation", PAGES)
    return mode, page
