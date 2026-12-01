"""Reusable count visualizations; no sporting metrics are recalculated."""

import plotly.graph_objects as go

RED = "#E31837"
BLUE = "#3478F6"
GREEN = "#00C9A7"
GRAY = "#64748B"


def _style(fig, height):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#16181D",
        plot_bgcolor="#16181D",
        height=height,
        margin={"l": 20, "r": 25, "t": 30, "b": 30},
        font={"color": "#F4F4F5"},
    )
    return fig


def count_chart(series, label, *, horizontal=False, color=RED):
    """Use explicit categorical axes, including single-month snapshots."""
    labels = [str(value) for value in series.index]
    counts = [int(value) for value in series]
    fig = go.Figure(
        go.Bar(
            x=counts if horizontal else labels,
            y=labels if horizontal else counts,
            orientation="h" if horizontal else "v",
            marker_color=color,
            text=counts,
            textposition="auto",
        )
    )
    step = max(1, (max(counts, default=0) + 4) // 5)
    if horizontal:
        fig.update_yaxes(type="category", autorange="reversed", title=None)
        fig.update_xaxes(dtick=step, rangemode="tozero", title="Fights")
    else:
        fig.update_xaxes(type="category", title=label)
        fig.update_yaxes(dtick=step, rangemode="tozero", title="Fights")
        fig.update_traces(width=0.55)
        if len(labels) > 12:
            stride = (len(labels) + 11) // 12
            fig.update_xaxes(tickmode="array", tickvals=labels[::stride], tickangle=0)
            fig.update_traces(textposition="none")
    return _style(fig, max(300, 30 * len(labels) + 80) if horizontal else 300)


def donut_chart(series, colors, center):
    """Display counts with an explicit color mapping and central annotation."""
    labels = [str(value) for value in series.index]
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=[int(value) for value in series],
            hole=0.68,
            sort=False,
            marker={"colors": [colors.get(label, GRAY) for label in labels]},
            textinfo="percent",
            texttemplate="%{percent:.1%}",
            hovertemplate="%{label}: %{value} (%{percent})<extra></extra>",
        )
    )
    fig.add_annotation(text=center, x=0.5, y=0.5, showarrow=False, font={"size": 23})
    fig.update_layout(legend={"orientation": "h", "y": -0.1})
    return _style(fig, 320)
