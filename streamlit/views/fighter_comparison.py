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
from components.octagon import fighter_card, section_label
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
    scope_option = st.selectbox(
        "Shared summary scope",
        ["Overall", *sorted(categories[0] & categories[1])],
        key=f"comparison_scope_{first}_{second}",
    )
    scope = None if scope_option == "Overall" else scope_option
    rows = [select_summary(overall, divisions, x, scope) for x in (first, second)]
    if any(row.empty for row in rows):
        st.info("No comparable summaries available.")
        return
    a, b = [row.iloc[0] for row in rows]
    red, blue = st.columns(2)
    with red:
        fighter_card(a, "red")
    with blue:
        fighter_card(b, "blue")
    section_label("01", "MATCHUP TELEMETRY", "Shared summary scope")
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
    radar_fields = [
        k for k in METRICS
        if k.endswith("_pct") and k != "control_pct"
        and pd.notna(a[k]) and pd.notna(b[k])
        and 0 <= a[k] <= 100 and 0 <= b[k] <= 100
    ]
    if len(radar_fields) >= 3:
        radar = go.Figure()
        for row, name, color in [(a, "Red corner", "#FF4560"), (b, "Blue corner", "#5995FF")]:
            axes = [METRICS[k] for k in radar_fields]
            values = [float(row[k]) for k in radar_fields]
            radar.add_scatterpolar(
                r=[*values, values[0]], theta=[*axes, axes[0]], name=name,
                fill="toself", line_color=color,
                fillcolor="rgba(255,69,96,0.16)" if name == "Red corner"
                else "rgba(89,149,255,0.16)",
                line_width=3,
            )
        radar.update_layout(
            polar={"bgcolor": "#16181D", "radialaxis": {"range": [0, 100]}},
            height=420, margin={"l": 70, "r": 70, "t": 35, "b": 35},
        )
        polish_chart(radar, key="matchup_radar")
        st.caption("Radar includes shared, available bounded percentages only; no composite score.")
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
    section_label("02", "HEAD-TO-HEAD HISTORY", "Direct encounters")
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
                    "winner_name",
                    "method",
                ]
            ],
            hide_index=True,
        )
