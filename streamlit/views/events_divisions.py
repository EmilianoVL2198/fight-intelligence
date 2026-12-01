"""Event summaries and original weight classes with fight-level drill-down."""

import pandas as pd
from components.charts import BLUE, count_chart
from components.event_filters import event_fights, filter_events
from components.presentation import display_table, polish_chart

import streamlit as st


def _details(frame):
    columns = [
        "event_date",
        "event_name",
        "r_fighter_id",
        "r_fighter_name",
        "b_fighter_id",
        "b_fighter_name",
        "weight_class",
        "result_status",
        "winner_id",
        "method",
        "fight_stats_available",
    ]
    table = frame[columns].copy()
    table["event_date"] = pd.to_datetime(table["event_date"]).dt.strftime("%Y-%m-%d")
    display_table(table, hide_index=True)


def render(provider):
    st.header("Events & Divisions")
    events = provider.read("vw_event_summary")
    weights = provider.read("vw_weight_class_summary")
    fights = provider.read("vw_fight_overview")
    for col, label, value in zip(
        st.columns(3),
        ("Events", "Fights", "Weight classes"),
        (len(events), len(fights), len(weights)),
        strict=True,
    ):
        with col.container(border=True):
            st.metric(label, f"{value:,}")
    st.caption("Global snapshot — unaffected by filters")
    event_tab, division_tab = st.tabs(["Events", "Divisions"])
    with event_tab:
        if events.empty:
            st.info("No events available.")
        else:
            dates = pd.to_datetime(events["event_date"])
            first, last = dates.min().date(), dates.max().date()
            selected = st.date_input(
                "Event dates", (first, last), min_value=first, max_value=last
            )
            if len(selected) != 2:
                st.info("Select both dates.")
            else:
                filtered = filter_events(events, *selected).sort_values(
                    "event_date", ascending=False
                )
                display_table(filtered, hide_index=True)
                if filtered.empty:
                    st.info("No events match the selected dates.")
                else:
                    labels = {
                        r.event_id: f"{r.event_name if pd.notna(r.event_name) else 'Unknown event'} [{r.event_id}]"
                        for r in filtered.itertuples()
                    }
                    chosen = st.selectbox(
                        "Event details", list(labels), format_func=labels.get
                    )
                    _details(event_fights(fights, chosen))
    with division_tab:
        st.caption(
            "Official all-time weight-class summaries; event date filter does not apply here."
        )
        if weights.empty:
            st.info("No weight classes available.")
        else:
            statuses = sorted(
                weights["classification_status"].dropna().unique().tolist()
            )
            selected_status = st.multiselect(
                "Classification status", statuses, default=statuses
            )
            filtered = weights.loc[
                weights["classification_status"].isin(selected_status)
            ]
            if filtered.empty:
                st.info("No weight classes match the selection.")
            else:
                ordered = filtered.sort_values(
                    ["fights", "weight_class"], ascending=[False, True]
                )
                polish_chart(
                    count_chart(
                        ordered.head(15).set_index("weight_class")["fights"],
                        "Weight class",
                        horizontal=True,
                        color=BLUE,
                    ),
                    use_container_width=True,
                )
                display_table(ordered, hide_index=True)
                chosen = st.selectbox(
                    "Weight class details", ordered["weight_class"].tolist()
                )
                _details(fights.loc[fights["weight_class"].eq(chosen)])
