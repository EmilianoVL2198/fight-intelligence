"""Audit published SERVING and a disposable rebuild without writing to production."""

import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Utilidades.config import PROCESSED_DIR, SERVING_DB
from Utilidades.serving import build_serving, validate_views
from Utilidades.serving_dimensions import build_dimensions
from Utilidades.serving_draft import (
    TABLES,
    metadata,
    validate_persisted,
    verify_sources,
)
from Utilidades.serving_facts import build_facts
from Utilidades.serving_sources import read_sources, sha256
from Utilidades.serving_validation import validate_model


def main():
    output = Path(sys.argv[1]).resolve()
    output.mkdir(parents=True, exist_ok=False)
    before = sha256(SERVING_DB.read_bytes())
    master, fighter, manifest, digest = read_sources(PROCESSED_DIR)
    tables = {**build_dimensions(master, fighter), **build_facts(master)}
    comparisons = validate_model(master, fighter, tables)
    tables["serving_metadata"] = metadata(manifest, digest)
    checks = []

    def record(name, observed, expected):
        checks.append(
            {
                "check": name,
                "observed": observed,
                "expected": expected,
                "passed": observed == expected,
            }
        )

    with duckdb.connect(str(SERVING_DB), read_only=True) as con:
        tables["serving_metadata"]["built_at"] = tables["serving_metadata"][
            "dataset"
        ].map(
            dict(
                con.execute("SELECT dataset, built_at FROM serving_metadata").fetchall()
            )
        )
        validate_persisted(con, tables)
        counts = validate_views(con)
        for name in TABLES:
            record(
                name,
                con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0],
                len(tables[name]),
            )
        constraints = con.execute(
            "SELECT table_name, constraint_type, constraint_column_names, referenced_table, referenced_column_names FROM duckdb_constraints() WHERE constraint_type IN ('PRIMARY KEY','FOREIGN KEY') AND schema_name='main'"
        ).fetchall()
        record(
            "primary_key_constraints",
            sum(r[1] == "PRIMARY KEY" for r in constraints),
            7,
        )
        record(
            "foreign_key_constraints",
            sum(r[1] == "FOREIGN KEY" for r in constraints),
            10,
        )
        for table, kind, cols, target, refs in constraints:
            key = ", ".join(cols)
            if kind == "PRIMARY KEY":
                sql = f"SELECT COUNT(*) FROM (SELECT {key} FROM {table} GROUP BY {key} HAVING COUNT(*) > 1) t"
                record(f"PK {table} duplicates", con.execute(sql).fetchone()[0], 0)
                nulls = " OR ".join(f"{c} IS NULL" for c in cols)
                record(
                    f"PK {table} nulls",
                    con.execute(
                        f"SELECT COUNT(*) FROM {table} WHERE {nulls}"
                    ).fetchone()[0],
                    0,
                )
            else:
                join = " AND ".join(
                    f"a.{c}=b.{r}" for c, r in zip(cols, refs, strict=True)
                )
                present = " AND ".join(f"a.{c} IS NOT NULL" for c in cols)
                sql = f"SELECT COUNT(*) FROM {table} a WHERE {present} AND NOT EXISTS (SELECT 1 FROM {target} b WHERE {join})"
                record(f"FK {table}.{key} orphans", con.execute(sql).fetchone()[0], 0)
        record(
            "two participations per fight",
            con.execute(
                "SELECT COUNT(*) FROM (SELECT f.fight_id FROM fact_fight f LEFT JOIN fact_fighter_performance p USING(fight_id) GROUP BY f.fight_id HAVING COUNT(p.fighter_id) != 2) t"
            ).fetchone()[0],
            0,
        )
        with TemporaryDirectory(prefix="serving-audit-") as tmp:
            candidate = Path(tmp) / "rebuild.db"
            build_serving(PROCESSED_DIR, candidate)
            con.execute(
                f"ATTACH '{str(candidate).replace(chr(39), chr(39) * 2)}' AS rebuilt (READ_ONLY)"
            )
            for name in (*TABLES, *counts):
                columns = "*" if name != "serving_metadata" else "* EXCLUDE (built_at)"
                for left, right in [
                    (name, f"rebuilt.main.{name}"),
                    (f"rebuilt.main.{name}", name),
                ]:
                    sql = f"SELECT COUNT(*) FROM (SELECT {columns} FROM {left} EXCEPT ALL SELECT {columns} FROM {right}) t"
                    record(
                        f"rebuild {left} minus {right}",
                        con.execute(sql).fetchone()[0],
                        0,
                    )
            con.execute("DETACH rebuilt")
    verify_sources(PROCESSED_DIR, manifest, digest)
    record("production SHA-256 unchanged", sha256(SERVING_DB.read_bytes()), before)
    result = {
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "manifest_sha256": digest,
        "database_sha256": before,
        "source_comparisons": comparisons,
        "views": counts,
        "checks": checks,
        "passed": all(c["passed"] for c in checks),
    }
    (output / "audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (output / "checks.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["check", "observed", "expected", "passed"]
        )
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
