"""Display-only formatting shared by dashboard pages."""

import pandas as pd

LABELS = {
    "fighter_id": "Fighter ID",
    "event_date": "Date",
    "event_id": "Event ID",
    "fight_id": "Fight ID",
    "r_fighter_id": "Red fighter ID",
    "b_fighter_id": "Blue fighter ID",
    "r_fighter_name": "Red fighter",
    "b_fighter_name": "Blue fighter",
    "stats_fights": "Fights with stats",
    "timed_stats_fights": "Timed fights with stats",
    "fight_stats_available": "Stats available",
    "all_fight_stats_zero": "All stats zero",
    "duration_unresolved": "Unresolved duration",
}


def format_table(frame):
    """Copy for display; never alter source data or replace numeric nulls with zero."""
    table = frame.copy()
    if "event_date" in table:
        table["event_date"] = pd.to_datetime(table["event_date"]).dt.strftime(
            "%Y-%m-%d"
        )
    for column in table.select_dtypes(include=["object", "string"]).columns:
        table[column] = table[column].astype("string").fillna("N/A")
    return table.rename(
        columns={
            c: LABELS.get(c, c.replace("_", " ").capitalize())
            for c in table
            if "_" in c
        }
    )


def status_color(value):
    return {
        "PASS": "color: #22C55E; font-weight: bold",
        "FAIL": "color: #EF4444; font-weight: bold",
    }.get(value, "")


def display_table(frame, **kwargs):
    import streamlit as st

    table = format_table(frame)
    if "Status" in table and table["Status"].isin(["PASS", "FAIL"]).all():
        table = table.style.map(status_color, subset=["Status"])
    return st.dataframe(table, **kwargs)


def polish_chart(fig, **kwargs):
    import streamlit as st

    fig.update_layout(
        paper_bgcolor="#161D27", plot_bgcolor="#161D27", font_color="#F8FAFC"
    )
    bars = [
        trace for trace in fig.data if trace.type == "bar" and trace.orientation == "h"
    ]
    if bars:
        size = max(len(trace.y) for trace in bars)
        fig.update_layout(
            height=max(210, 34 * size + 100),
            margin={"l": 20, "r": 40, "t": 25, "b": 45},
        )
        fig.update_yaxes(automargin=True)
        if len(bars) == 1:
            for label, value in zip(bars[0].y, bars[0].x, strict=True):
                if value == 0:
                    fig.add_annotation(
                        x=0,
                        y=label,
                        text="0",
                        showarrow=False,
                        xanchor="left",
                        xshift=5,
                    )
    return st.plotly_chart(fig, **kwargs)


def apply_style():
    import streamlit as st

    st.markdown(
        """<style>
        [data-testid="stMetricLabel"] {height: auto !important; min-height: 2.6em;}
        [data-testid="stMetricLabel"] p {white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
        </style>""",
        unsafe_allow_html=True,
    )
