"""Rankings at official overall or original weight-class grain."""

import plotly.graph_objects as go
from components.fighter_metrics import fighter_labels
from components.octagon import section_label
from components.presentation import display_table, polish_chart
from components.ranking_metrics import RANK_METRICS, rank_fighters

import streamlit as st


def render(provider):
    st.header("Rankings")
    section_label("01", "LEADERBOARD", "Historical summary metrics")
    overall = provider.read("vw_fighter_summary")
    divisions = provider.read("vw_fighter_division_summary")
    categories = sorted(divisions["weight_class"].unique().tolist())
    scope = st.selectbox(
        "Ranking scope",
        [None, *categories],
        format_func=lambda x: "Overall" if x is None else x,
    )
    frame = (
        overall if scope is None else divisions.loc[divisions["weight_class"].eq(scope)]
    )
    left, right = st.columns(2)
    metric = left.selectbox(
        "Ranking metric", list(RANK_METRICS), format_func=RANK_METRICS.get
    )
    limit = right.selectbox("Top fighters", [10, 20, 50], index=1)
    left, right = st.columns(2)
    minimum = left.number_input("Minimum fights", min_value=1, value=1, step=1)
    stats = right.number_input(
        "Minimum fights with stats", min_value=0, value=0, step=1
    )
    st.caption(
        "Historical summary metrics. Missing values excluded; ties ordered by fighter ID. "
        "Lower is better for strikes absorbed/min; other metrics are descending, not a prediction."
    )
    ranked = rank_fighters(frame, metric, minimum, stats, limit)
    if ranked.empty:
        st.info("No fighters meet the selected criteria.")
        return
    labels = fighter_labels(ranked)
    names = ranked["fighter_id"].map(labels).tolist()
    values = ranked[metric].astype(float).tolist()
    fmt = ",.0f" if metric == "wins" else ".1f"
    section_label("02", "TOP CONTENDERS", RANK_METRICS[metric])
    for position, col in enumerate(st.columns(min(3, len(ranked)))):
        with col.container(border=True):
            st.caption(f"RANK / {position + 1:02d}")
            st.subheader(names[position].rsplit(" [", 1)[0])
            st.metric(RANK_METRICS[metric], format(values[position], fmt))
            st.caption(f"{int(ranked.iloc[position]['fights'])} fights")
    section_label("03", "FIELD COMPARISON", "Ranked by selected metric")
    fig = go.Figure(
        go.Bar(
            x=values,
            y=names,
            orientation="h",
            marker_color=["#FF4560" if i == 0 else "#64748B" for i in range(len(names))],
            text=[format(v, fmt) for v in values],
            textposition="auto",
        )
    )
    fig.update_yaxes(type="category", autorange="reversed")
    fig.update_xaxes(title=RANK_METRICS[metric], rangemode="tozero")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#161D27",
        plot_bgcolor="#161D27",
        height=max(300, 28 * len(names) + 100),
    )
    polish_chart(fig, use_container_width=True)
    section_label("04", "HISTORICAL RANKINGS", "Full selected ranking")
    table = ranked[
        ["fighter_id", "fights", "stats_fights", "timed_stats_fights", metric]
    ].copy()
    table.insert(0, "Fighter", names)
    table = table.drop(columns="fighter_id")
    table.insert(0, "Position", range(1, len(table) + 1))
    display_table(table.rename(columns={metric: RANK_METRICS[metric]}), hide_index=True)
