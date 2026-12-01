"""Individual fighter analysis."""

import pandas as pd
from components.fighter_metrics import (
    METRICS,
    display_value,
    fighter_labels,
    select_summary,
)
from components.octagon import fighter_card, section_label
from components.presentation import display_table

import streamlit as st


def render(provider):
    st.header("Fighter Explorer")
    overall = provider.read("vw_fighter_summary")
    divisions = provider.read("vw_fighter_division_summary")
    labels = fighter_labels(overall)
    if not labels:
        st.info("No participating fighters available.")
        return
    fighter = st.selectbox(
        "Fighter", list(labels), format_func=labels.__getitem__, key="explorer_fighter"
    )
    categories = (
        divisions.loc[divisions["fighter_id"].eq(fighter), "weight_class"]
        .dropna()
        .unique()
        .tolist()
    )
    scope_option = st.selectbox(
        "Summary scope",
        ["Overall", *sorted(categories)],
        key=f"explorer_scope_{fighter}",
    )
    scope = None if scope_option == "Overall" else scope_option
    selected = select_summary(overall, divisions, fighter, scope)
    if selected.empty:
        st.info("No summary available.")
        return
    row = selected.iloc[0]
    fighter_card(row)
    section_label("01", "TECHNICAL PERFORMANCE", "Official summary")
    cols = st.columns(3)
    for col, key in zip(cols, ("sig_str_accuracy_pct", "td_accuracy_pct", "finish_win_pct"), strict=True):
        value = display_value(row[key])
        col.metric(METRICS[key], value if value == "N/A" else f"{value}%", border=True)
    display_table(
        pd.DataFrame(
            {
                "Metric": list(METRICS.values()),
                "Value": [display_value(row[k]) for k in METRICS],
            }
        ),
        hide_index=True,
    )
    section_label("02", "FIGHT HISTORY", "Chronological archive")
    history = provider.read("vw_fighter_performance")
    history = history.loc[history["fighter_id"].eq(fighter)]
    if scope is not None:
        history = history.loc[history["weight_class"].eq(scope)]
    dates = pd.to_datetime(history["event_date"]).dropna()
    if not dates.empty:
        period = st.date_input(
            "History dates (summary unaffected)",
            (dates.min().date(), dates.max().date()),
            key=f"history_{fighter}_{scope}",
        )
        if len(period) != 2:
            st.info("Select both dates.")
            return
        history = history.loc[
            pd.to_datetime(history["event_date"]).dt.date.between(*period)
        ]
    if history.empty:
        st.info("No fights match the history filters.")
    else:
        display_table(
            history.sort_values("event_date", ascending=False)[
                [
                    "event_date",
                    "opponent_id",
                    "opponent_name",
                    "outcome",
                    "method",
                    "weight_class",
                    "fight_stats_available",
                ]
            ],
            hide_index=True,
        )
