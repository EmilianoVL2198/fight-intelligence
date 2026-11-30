"""Global data-quality dashboard and fight-level inspection."""

import pandas as pd
from components.charts import BLUE, GRAY, GREEN, donut_chart
from components.presentation import display_table, polish_chart
from components.quality_metrics import (
    classification_counts,
    consistency_checks,
    percentage,
    quality_issues,
)

import streamlit as st


def _coverage(title, part, total, labels, color):
    st.subheader(title)
    rate = percentage(part, total)
    if rate is None:
        st.info("No records available.")
        return
    if not 0 <= part <= total:
        st.warning("Inconsistent coverage counts.")
        return
    counts = pd.Series([part, total - part], index=labels)
    polish_chart(
        donut_chart(counts, {labels[0]: color, labels[1]: GRAY}, f"{rate:.1f}%"),
        use_container_width=True,
        key=title,
    )
    st.caption(f"{part:,} of {total:,} records")


def render(provider):
    st.header("Data Quality")
    st.caption("Global snapshot — unaffected by filters. Counts from SERVING views.")
    quality = provider.read("vw_data_quality")
    fights = provider.read("vw_fight_overview")
    weights = provider.read("vw_weight_class_summary")
    row = quality.iloc[0]
    metrics = [
        ("Total fights", "fights"),
        ("Fights with statistics", "fights_with_stats"),
        ("Fights without statistics", "fights_without_stats"),
        ("Catalog fighters", "fighters"),
        ("Participating fighters", "participating_fighters"),
        ("Fighters without participation", "fighters_without_participation"),
        ("Unresolved durations", "duration_unresolved_fights"),
        ("Fighters with zero career statistics", "fighters_all_career_stats_zero"),
    ]
    for start in range(0, len(metrics), 4):
        for col, (label, field) in zip(
            st.columns(4), metrics[start : start + 4], strict=True
        ):
            with col.container(border=True):
                st.metric(label, f"{int(row[field]):,}")
    left, right = st.columns(2)
    with left.container(border=True):
        _coverage(
            "Statistical coverage",
            int(row["fights_with_stats"]),
            int(row["fights"]),
            ("Available", "Unavailable"),
            GREEN,
        )
    with right.container(border=True):
        _coverage(
            "Fighter participation",
            int(row["participating_fighters"]),
            int(row["fighters"]),
            ("Participating", "No participation"),
            BLUE,
        )
    st.subheader("Weight-class classification")
    counts = classification_counts(weights)
    counts.index = counts.index.fillna("Missing status")
    if counts.empty or counts.sum() == 0:
        st.info("No classification records available.")
    else:
        polish_chart(
            donut_chart(
                counts,
                {"exact": GREEN, "mapped": BLUE, "unresolved": "#F59E0B"},
                f"{int(counts.sum()):,}",
            ),
            use_container_width=True,
            key="classification",
        )
        display_table(counts.rename("Fights").reset_index(), hide_index=True)
    st.caption("Classification counts are weighted by fights, not by number of labels.")
    st.subheader("Quality checks")
    checks = consistency_checks(row, fights, weights)
    display_table(
        pd.DataFrame(
            {
                "Check": list(checks),
                "Status": ["PASS" if v else "FAIL" for v in checks.values()],
            }
        ),
        hide_index=True,
    )
    if not all(checks.values()):
        st.warning("View counts disagree. Review the SERVING snapshot.")
    st.caption("These are consumer consistency checks, not a full pipeline audit.")
    st.subheader("Inspect fight records")
    issue = st.selectbox(
        "Quality issue",
        ["Missing statistics", "Unresolved duration", "All fight statistics zero"],
    )
    selected = quality_issues(fights, issue)
    st.caption(f"{len(selected):,} matching fights. Issues may overlap.")
    if selected.empty:
        st.info("No fights match this issue.")
    else:
        columns = [
            "fight_id",
            "event_date",
            "event_name",
            "weight_class",
            "fight_stats_available",
            "duration_unresolved",
            "all_fight_stats_zero",
        ]
        display_table(selected[columns], hide_index=True)
    st.caption(
        "Missing statistics are not equivalent to zero-valued statistics. Career-zero and non-participation counts are catalog-level indicators."
    )
