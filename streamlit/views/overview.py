"""Overview uses counts at fight grain and global official quality totals."""

import pandas as pd
from components.charts import BLUE, GRAY, GREEN, RED, count_chart, donut_chart
from components.filters import filter_fights
from components.metrics import fight_counts
from components.octagon import archive_hero, section_label
from components.presentation import polish_chart

import streamlit as st


def _chart(title, series, figure):
    with st.container(border=True):
        st.subheader(title)
        if series.empty:
            st.info("No observations.")
        else:
            polish_chart(figure, width="stretch")


def render(provider):
    st.header("Overview")
    fights = provider.read("vw_fight_overview")
    quality = provider.read("vw_data_quality").iloc[0]
    archive_hero(fights)
    section_label("01", "GLOBAL SNAPSHOT", "Unaffected by filters")
    for col, label, key, accent in zip(
        st.columns(3),
        ("Total fights", "Catalog fighters", "Fights with stats"),
        ("fights", "fighters", "fights_with_stats"),
        (RED, BLUE, GREEN),
        strict=True,
    ):
        with col.container(border=True):
            st.metric(label, f"{int(quality[key]):,}")
            st.markdown(
                f'<div style="height:3px;background:{accent};border-radius:3px"></div>',
                unsafe_allow_html=True,
            )
    if fights.empty:
        st.info("No fights available.")
        return
    section_label("02", "EXPLORE THE ARCHIVE", "Date and weight class")
    dates = pd.to_datetime(fights["event_date"])
    first, last = dates.min().date(), dates.max().date()
    selected = st.date_input(
        "Event date range", (first, last), min_value=first, max_value=last
    )
    categories = sorted(fights["weight_class"].dropna().unique().tolist())
    all_categories = st.checkbox("All weight classes", value=True)
    chosen = categories if all_categories else st.multiselect(
        "Original weight classes", categories, default=[]
    )
    if len(selected) != 2:
        st.info("Select both dates.")
        return
    filtered = filter_fights(fights, *selected, chosen)
    section_label("03", "FIGHT INTELLIGENCE", "Filtered snapshot")
    st.subheader("Filtered fights")
    counts = fight_counts(filtered)
    for col, (label, value) in zip(st.columns(4), counts.items(), strict=True):
        with col.container(border=True):
            st.metric(label, f"{value:,}")
    if filtered.empty:
        st.info("No fights match the filters.")
        return
    activity = (
        pd.to_datetime(filtered["event_date"])
        .dt.strftime("%Y-%m")
        .value_counts()
        .sort_index()
    )
    outcomes = (
        filtered["result_status"]
        .value_counts()
        .rename(index={"win": "Decisive", "draw": "Draw", "no_contest": "No contest"})
    )
    methods = (
        filtered.loc[filtered["result_status"].eq("win"), "method"]
        .fillna("N/D")
        .value_counts()
    )
    weights = filtered["weight_class"].value_counts().head(15)
    available = counts["Fights with stats"]
    coverage = pd.Series(
        {"Available": available, "Unavailable": len(filtered) - available}
    )
    _chart("Fight activity", activity, count_chart(activity, "Month"))
    left, right = st.columns(2)
    with left:
        _chart(
            "Fight outcomes",
            outcomes,
            donut_chart(
                outcomes,
                {"Decisive": RED, "Draw": BLUE, "No contest": GRAY},
                f"{len(filtered):,}",
            ),
        )
    with right:
        _chart(
            "Statistical coverage",
            coverage,
            donut_chart(
                coverage,
                {"Available": GREEN, "Unavailable": GRAY},
                f"{available / len(filtered):.1%}",
            ),
        )
    _chart(
        "Weight classes — top 15",
        weights,
        count_chart(weights, "Weight class", horizontal=True, color=BLUE),
    )
    _chart(
        "Victory methods",
        methods,
        count_chart(methods, "Method", horizontal=True),
    )
