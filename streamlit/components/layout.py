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
    st.sidebar.title("FIGHT INTELLIGENCE")
    st.sidebar.caption("COMBAT SPORTS ANALYTICS")
    mode = st.sidebar.radio("Data source", ("DEMO", "SERVING"))
    page = st.sidebar.radio("Navigation", PAGES)
    return mode, page
