"""Export academic before/after quality measurements."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from .config import EXTRACTED_DB, PROCESSED_DIR, REPORTS_DIR
from .quality import (
    calculate_completeness,
    calculate_sha256,
    count_duplicates,
    validate_natural_key,
)
from .transformation import read_extracted

KEYS = {"master": "fight_id", "fighter": "fighter_id"}
FIELDS = ("indicator", "scope", "before", "after", "unit", "interpretation")


def compare_quality(before, after, key):
    """Measure comparable scopes and verify identity and row lineage."""
    rows = []

    def add(indicator, scope, left, right, unit, note):
        rows.append(
            dict(zip(FIELDS, (indicator, scope, left, right, unit, note), strict=True))
        )

    if not set(before.columns).issubset(after.columns):
        raise ValueError("Original columns missing")
    for frame in (before, after):
        if not validate_natural_key(frame, key)["is_valid"]:
            raise ValueError("Invalid natural key")
    left = before.set_index(key)["row_hash"].sort_index()
    right = after.set_index(key)["row_hash"].sort_index()
    if left.isna().any() or right.isna().any() or not left.index.equals(right.index):
        raise ValueError("Identity or lineage mismatch")
    if not left.astype(str).equals(right.astype(str)):
        raise ValueError("Row hash mismatch")
    add("rows", "global", len(before), len(after), "rows", "Row conservation")
    add(
        "columns",
        "global",
        len(before.columns),
        len(after.columns),
        "columns",
        "Schema expansion",
    )
    for metric in ("null_values", "blank_values", "duplicate_values", "unique_values"):
        add(
            metric,
            "natural_key",
            validate_natural_key(before, key)[metric],
            validate_natural_key(after, key)[metric],
            "rows",
            "Natural key audit",
        )
    add(
        "duplicate_rows",
        "global",
        count_duplicates(before),
        count_duplicates(after),
        "rows",
        "Full row duplicates",
    )
    add(
        "row_hash_matched",
        "lineage",
        len(left),
        len(right),
        "rows",
        "Matched by natural key; hashes preserved, not recomputed",
    )
    shared = list(before.columns)
    new = [column for column in after.columns if column not in shared]
    for scope, a, b in (
        ("global", before, after),
        ("shared", before, after[shared]),
        ("derived", None, after[new]),
    ):
        if b.empty:
            continue
        first = calculate_completeness(a) if a is not None else {}
        for metric, value in calculate_completeness(b).items():
            unit = "percent" if metric == "completeness_percentage" else "cells"
            add(
                metric,
                scope,
                first.get(metric),
                value,
                unit,
                "Nulls and blank strings count as missing; empty before means not applicable",
            )
    for column in new:
        if column.endswith("_zero") or column in (
            "duration_unresolved",
            "fight_stats_available",
        ):
            add(
                column,
                "derived_flag",
                None,
                int(after[column].sum()),
                "rows",
                "True flag count; not applicable before",
            )
    return rows


def export_quality(
    extracted_db=EXTRACTED_DB, processed_dir=PROCESSED_DIR, reports_dir=REPORTS_DIR
):
    """Read validated snapshots and publish deterministic CSV reports."""
    processed_dir, reports_dir = Path(processed_dir), Path(reports_dir)
    manifest_path = processed_dir / "transformation_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["contract_version"] != "1.0":
        raise ValueError("Unsupported contract")
    frames, metadata = read_extracted(extracted_db)
    reports = {}
    for name, key in KEYS.items():
        entry = manifest["datasets"][name]
        meta = metadata[name]
        path = processed_dir / f"{name}.parquet"
        if calculate_sha256(path) != entry["sha256"]:
            raise ValueError(f"{name}: artifact hash mismatch")
        if any(
            meta[field] != entry[field] for field in ("extraction_id", "source_sha256")
        ):
            raise ValueError(f"{name}: extraction metadata mismatch")
        after = pd.read_parquet(path)
        if after.shape != (entry["rows"], entry["columns"]):
            raise ValueError(f"{name}: shape mismatch")
        rows = compare_quality(frames[name], after, key)
        flags = {
            row["indicator"]: row["after"]
            for row in rows
            if row["scope"] == "derived_flag"
        }
        if flags != entry["quality"]:
            raise ValueError(f"{name}: quality mismatch")
        reports[f"calidad_transformed_{name}.csv"] = rows
    reports_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=reports_dir) as temporary:
        for filename, rows in reports.items():
            with (Path(temporary) / filename).open(
                "w", encoding="utf-8", newline=""
            ) as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
        for filename in reports:
            (Path(temporary) / filename).replace(reports_dir / filename)
    return {filename: len(rows) for filename, rows in reports.items()}


if __name__ == "__main__":
    print(json.dumps(export_quality(), indent=2))
