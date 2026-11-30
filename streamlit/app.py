"""Fight Intelligence entry point."""

import sys
from pathlib import Path
from subprocess import TimeoutExpired

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from components.layout import navigation
from data_access.demo_provider import DemoProvider
from data_access.duckdb_provider import DuckDBProvider
from views.overview import render

from Utilidades.config import SERVING_DB

st.set_page_config(page_title="Fight Intelligence", page_icon="🥊", layout="wide")
from components.presentation import apply_style

apply_style()
mode, page = navigation()
if mode == "DEMO":
    st.warning("DEMO — synthetic data, not academic results.")
    provider = DemoProvider()
else:
    st.info("SERVING — real data source, read-only.")
    provider = DuckDBProvider(SERVING_DB)
if page in (
    "Overview",
    "Fighter Explorer",
    "Fighter Comparison",
    "Rankings",
    "Events & Divisions",
    "Data Quality",
):
    try:
        if page == "Fighter Explorer":
            from views.fighter_explorer import render as render_explorer

            render_explorer(provider)
        elif page == "Fighter Comparison":
            from views.fighter_comparison import render as render_comparison

            render_comparison(provider)
        elif page == "Rankings":
            from views.rankings import render as render_rankings

            render_rankings(provider)
        elif page == "Events & Divisions":
            from views.events_divisions import render as render_events

            render_events(provider)
        elif page == "Data Quality":
            from views.data_quality import render as render_quality

            render_quality(provider)
        else:
            render(provider)
    except (OSError, RuntimeError, ValueError, TimeoutExpired) as exc:
        st.error(f"{mode} data unavailable: {exc}")
else:
    st.header(page)
    st.info("This module is planned for a later block.")
