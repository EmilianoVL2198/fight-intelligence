"""Individual fighter analysis."""

import pandas as pd
from components.fighter_metrics import (
    METRICS,
    display_value,
    fighter_labels,
    select_summary,
)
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
    scope = st.selectbox(
        "Summary scope",
        [None, *sorted(categories)],
        format_func=lambda x: "Overall" if x is None else x,
        key="explorer_scope",
    )
    selected = select_summary(overall, divisions, fighter, scope)
    if selected.empty:
        st.info("No summary available.")
        return
    row = selected.iloc[0]
    st.subheader(labels[fighter])
    cols = st.columns(4)
    for col, field in zip(cols, ["wins", "losses", "draws", "no_contests"]):
        col.metric(field.replace("_", " ").title(), int(row[field]), border=True)
    st.caption(
        f"Fights: {row['fights']} | With stats: {row['stats_fights']} | Timed stats: {row['timed_stats_fights']}"
    )
    st.subheader("Technical performance")
    display_table(
        pd.DataFrame(
            {
                "Metric": list(METRICS.values()),
                "Value": [display_value(row[k]) for k in METRICS],
            }
        ),
        hide_index=True,
    )
    st.subheader("Fight history")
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
