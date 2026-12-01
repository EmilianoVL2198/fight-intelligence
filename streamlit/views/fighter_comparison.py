"""Descriptive comparison at a shared official summary grain."""

import pandas as pd
import plotly.graph_objects as go
from components.fighter_metrics import (
    METRICS,
    display_value,
    fighter_labels,
    head_to_head,
    select_summary,
)
from components.presentation import display_table, polish_chart

import streamlit as st


def render(provider):
    st.header("Fighter Comparison")
    overall = provider.read("vw_fighter_summary")
    divisions = provider.read("vw_fighter_division_summary")
    labels = fighter_labels(overall)
    if len(labels) < 2:
        st.info("At least two participating fighters are required.")
        return
    left, right = st.columns(2)
    first = left.selectbox(
        "Red corner", list(labels), format_func=labels.__getitem__, key="red_fighter"
    )
    second = right.selectbox(
        "Blue corner",
        [x for x in labels if x != first],
        format_func=labels.__getitem__,
        key="blue_fighter",
    )
    categories = [
        set(divisions.loc[divisions["fighter_id"].eq(x), "weight_class"].dropna())
        for x in (first, second)
    ]
    scope = st.selectbox(
        "Shared summary scope",
        [None, *sorted(categories[0] & categories[1])],
        format_func=lambda x: "Overall" if x is None else x,
        key="comparison_scope",
    )
    rows = [select_summary(overall, divisions, x, scope) for x in (first, second)]
    if any(row.empty for row in rows):
        st.info("No comparable summaries available.")
        return
    a, b = [row.iloc[0] for row in rows]
    for col, row, color, fid in [(left, a, "red", first), (right, b, "blue", second)]:
        with col.container(border=True):
            st.markdown(f":{color}[**{color.upper()} CORNER**]")
            st.text(labels[fid])
            st.metric("W – L – D", f"{row['wins']} – {row['losses']} – {row['draws']}")
            st.caption(
                f"Fights: {row['fights']} | NC: {row['no_contests']} | With stats: {row['stats_fights']} | Timed: {row['timed_stats_fights']}"
            )
    st.caption("Descriptive comparison only. N/A means unavailable, not zero.")
    display_table(
        pd.DataFrame(
            {
                "Metric": list(METRICS.values()),
                "Red corner": [display_value(a[k]) for k in METRICS],
                "Blue corner": [display_value(b[k]) for k in METRICS],
            }
        ),
        hide_index=True,
    )
    fields = [k for k in METRICS if k.endswith("_pct")]
    fig = go.Figure()
    for row, name, color in [
        (a, "Red corner", "#EF4444"),
        (b, "Blue corner", "#3B82F6"),
    ]:
        fig.add_bar(
            name=name,
            y=[METRICS[k] for k in fields],
            x=[None if pd.isna(row[k]) else float(row[k]) for k in fields],
            orientation="h",
            marker_color=color,
        )
    fig.update_layout(
        barmode="group", template="plotly_dark", xaxis_title="Percent", height=400
    )
    polish_chart(fig, key="fighter_comparison_chart")
    st.subheader("Head-to-head history")
    fights = head_to_head(provider.read("vw_fight_overview"), first, second)
    if scope is not None:
        fights = fights.loc[fights["weight_class"].eq(scope)]
    if fights.empty:
        st.info("No direct encounters in this scope.")
    else:
        display_table(
            fights[
                [
                    "event_date",
                    "event_name",
                    "weight_class",
                    "result_status",
                    "winner_id",
                    "method",
                ]
            ],
            hide_index=True,
        )
