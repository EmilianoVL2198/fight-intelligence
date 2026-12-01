"""Pruebas unitarias de la capa EXTRACTED."""

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import pytest

from Utilidades.extraction import (
    apply_snapshot_changes,
    create_snapshot_table,
    get_raw_metadata,
    initialize_extracted_database,
    persist_cdc_changes,
    read_previous_snapshot,
    read_raw_datasets,
    read_raw_table,
    register_extraction,
    run_extraction,
    snapshot_exists,
    validate_cdc_output,
    validate_change_set,
    validate_snapshot,
)


@pytest.fixture
def raw_database(tmp_path: Path) -> Path:
    """Crea una base RAW temporal para las pruebas."""

    db_path = tmp_path / "raw_test.db"

    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute("""
                CREATE TABLE raw_fighter (
                    fighter_id TEXT,
                    fighter_name TEXT,
                    weight_lbs TEXT,
                    stance TEXT
                )
            """)

        connection.executemany(
            "INSERT INTO raw_fighter VALUES (?, ?, ?, ?)",
            [
                ("F001", "Fighter A", "155", "Orthodox"),
                ("F002", "Fighter B", "170", ""),
                ("F003", "Fighter C", "185", "Southpaw"),
            ],
        )

    return db_path


@pytest.fixture
def extracted_database(tmp_path: Path) -> Path:
    """Crea una base EXTRACTED temporal."""

    db_path = tmp_path / "extracted_test.db"

    initialize_extracted_database(db_path)

    return db_path


def test_read_raw_table(raw_database: Path) -> None:
    """Comprueba la recuperación de registros RAW."""

    dataframe = read_raw_table(
        raw_database,
        "raw_fighter",
    )

    assert isinstance(dataframe, pd.DataFrame)
    assert dataframe.shape == (3, 4)
    assert dataframe["fighter_id"].nunique() == 3


def test_read_raw_table_preserves_values(
    raw_database: Path,
) -> None:
    """Comprueba que los valores originales se conservan."""

    dataframe = read_raw_table(
        raw_database,
        "raw_fighter",
    )

    fighter = dataframe.loc[dataframe["fighter_id"] == "F002"].iloc[0]

    assert fighter["weight_lbs"] == "170"
    assert fighter["stance"] == ""
    assert dataframe.isna().sum().sum() == 0


def test_read_raw_table_missing_database(
    tmp_path: Path,
) -> None:
    """Rechaza una base de datos inexistente."""

    db_path = tmp_path / "missing.db"

    with pytest.raises(FileNotFoundError):
        read_raw_table(db_path, "raw_fighter")

    assert not db_path.exists()


def test_read_raw_table_invalid_table(
    raw_database: Path,
) -> None:
    """Rechaza tablas no autorizadas."""

    with pytest.raises(ValueError):
        read_raw_table(raw_database, "invalid_table")


def test_initialize_extracted_database(
    extracted_database: Path,
) -> None:
    """Comprueba la creación de las tablas de control."""

    assert extracted_database.is_file()

    with closing(sqlite3.connect(extracted_database)) as connection:
        tables = {
            row[0]
            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """)
        }

    assert "extraction_metadata" in tables
    assert "cdc_changes" in tables


def test_initialize_extracted_database_idempotency(
    extracted_database: Path,
) -> None:
    """Comprueba que la inicialización puede repetirse."""

    initialize_extracted_database(extracted_database)
    initialize_extracted_database(extracted_database)

    with closing(sqlite3.connect(extracted_database)) as connection:
        count = connection.execute("""
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'table'
            AND name IN (
                'extraction_metadata',
                'cdc_changes'
            )
        """).fetchone()[0]

    assert count == 2


def test_extracted_database_integrity(
    extracted_database: Path,
) -> None:
    """Comprueba la integridad de SQLite."""

    with closing(sqlite3.connect(extracted_database)) as connection:
        result = connection.execute("PRAGMA integrity_check").fetchone()

        foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()

    assert result == ("ok",)
    assert foreign_keys == []


def test_invalid_metadata_counts(
    extracted_database: Path,
) -> None:
    """Rechaza conteos matemáticamente inconsistentes."""

    with (
        closing(sqlite3.connect(extracted_database)) as connection,
        pytest.raises(sqlite3.IntegrityError),
    ):
        connection.execute("""
                INSERT INTO extraction_metadata (
                    source_table,
                    target_table,
                    raw_ingestion_id,
                    source_sha256,
                    previous_count,
                    current_count,
                    inserted_count,
                    updated_count,
                    deleted_count,
                    unchanged_count,
                    extracted_at,
                    status
                )
                VALUES (
                    'raw_fighter',
                    'extracted_fighter',
                    1,
                    'test_hash',
                    0,
                    10,
                    5,
                    0,
                    0,
                    0,
                    '2026-11-27T00:00:00+00:00',
                    'SUCCESS'
                )
            """)


def test_invalid_cdc_operation(
    extracted_database: Path,
) -> None:
    """Rechaza operaciones CDC no permitidas."""

    with (
        closing(sqlite3.connect(extracted_database)) as connection,
        pytest.raises(sqlite3.IntegrityError),
    ):
        connection.execute("""
                INSERT INTO cdc_changes (
                    extraction_id,
                    record_id,
                    change_type,
                    previous_hash,
                    current_hash
                )
                VALUES (
                    1,
                    'F001',
                    'INVALID',
                    NULL,
                    'test_hash'
                )
            """)


def test_cdc_foreign_key(
    extracted_database: Path,
) -> None:
    """Rechaza cambios sin una extracción asociada."""

    with closing(sqlite3.connect(extracted_database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("""
                INSERT INTO cdc_changes (
                    extraction_id,
                    record_id,
                    change_type,
                    previous_hash,
                    current_hash
                )
                VALUES (
                    999,
                    'F001',
                    'INSERT',
                    NULL,
                    'test_hash'
                )
            """)


@pytest.fixture
def snapshot_database(extracted_database: Path) -> Path:
    """Crea un snapshot temporal con datos sintéticos."""

    with closing(sqlite3.connect(extracted_database)) as connection, connection:
        create_snapshot_table(
            connection,
            "raw_fighter",
            ["fighter_id", "fighter_name", "weight_lbs"],
        )

        connection.execute(
            """
                INSERT INTO extracted_fighter
                VALUES (?, ?, ?, ?)
                """,
            ("F001", "Fighter A", "155", "a" * 64),
        )

    return extracted_database


def test_snapshot_exists(snapshot_database: Path) -> None:
    """Detecta una tabla de snapshot existente."""

    with closing(sqlite3.connect(snapshot_database)) as connection:
        assert snapshot_exists(connection, "extracted_fighter")


def test_snapshot_does_not_exist(
    extracted_database: Path,
) -> None:
    """Detecta la ausencia de un snapshot."""

    with closing(sqlite3.connect(extracted_database)) as connection:
        assert not snapshot_exists(connection, "extracted_master")


def test_create_snapshot_table(
    snapshot_database: Path,
) -> None:
    """Valida la estructura SQL generada dinámicamente."""

    with closing(sqlite3.connect(snapshot_database)) as connection:
        schema = connection.execute("PRAGMA table_info(extracted_fighter)").fetchall()

    assert [row[1] for row in schema] == [
        "fighter_id",
        "fighter_name",
        "weight_lbs",
        "row_hash",
    ]

    assert all(row[2] == "TEXT" for row in schema)
    assert all(row[3] == 1 for row in schema)
    assert schema[0][5] == 1


@pytest.mark.parametrize(
    "columns",
    [
        ["fighter_name", "weight_lbs"],
        ["fighter_id", "fighter_id"],
        ["fighter_id", "row_hash"],
        ["fighter_id", ""],
    ],
)
def test_invalid_snapshot_columns(
    extracted_database: Path,
    columns: list[str],
) -> None:
    """Rechaza esquemas inválidos."""

    with closing(sqlite3.connect(extracted_database)) as connection:
        with pytest.raises(ValueError):
            create_snapshot_table(
                connection,
                "raw_fighter",
                columns,
            )

        assert not snapshot_exists(connection, "extracted_fighter")


@pytest.mark.parametrize(
    "record",
    [
        ("F001", "Duplicate", "170", "b" * 64),
        ("", "Empty ID", "170", "b" * 64),
        ("F002", None, "170", "b" * 64),
        ("F002", "Fighter B", "170", "invalid_hash"),
    ],
)
def test_snapshot_constraints(
    snapshot_database: Path,
    record: tuple[str | None, ...],
) -> None:
    """Rechaza registros que violan restricciones SQL."""

    with (
        closing(sqlite3.connect(snapshot_database)) as connection,
        pytest.raises(sqlite3.IntegrityError),
    ):
        connection.execute(
            """
                INSERT INTO extracted_fighter
                VALUES (?, ?, ?, ?)
                """,
            record,
        )


def test_read_empty_snapshot(
    extracted_database: Path,
) -> None:
    """Genera un snapshot vacío en la primera extracción."""

    with closing(sqlite3.connect(extracted_database)) as connection:
        dataframe = read_previous_snapshot(
            connection,
            "raw_fighter",
            ["fighter_id", "fighter_name"],
        )

    assert dataframe.empty
    assert dataframe.shape == (0, 3)

    assert dataframe.columns.tolist() == [
        "fighter_id",
        "fighter_name",
        "row_hash",
    ]


def test_read_existing_snapshot(
    snapshot_database: Path,
) -> None:
    """Recupera correctamente un snapshot poblado."""

    with closing(sqlite3.connect(snapshot_database)) as connection:
        dataframe = read_previous_snapshot(
            connection,
            "raw_fighter",
            ["fighter_id", "fighter_name", "weight_lbs"],
        )

    assert dataframe.shape == (1, 4)
    assert dataframe.iloc[0]["fighter_id"] == "F001"
    assert dataframe.iloc[0]["fighter_name"] == "Fighter A"
    assert dataframe.iloc[0]["weight_lbs"] == "155"
    assert dataframe.iloc[0]["row_hash"] == "a" * 64


def test_incompatible_snapshot_schema(
    snapshot_database: Path,
) -> None:
    """Detecta cambios incompatibles en el esquema."""

    with (
        closing(sqlite3.connect(snapshot_database)) as connection,
        pytest.raises(
            ValueError,
            match="Esquema incompatible",
        ),
    ):
        read_previous_snapshot(
            connection,
            "raw_fighter",
            [
                "fighter_id",
                "fighter_name",
                "weight_lbs",
                "new_column",
            ],
        )


def test_snapshot_creation_preserves_data(
    snapshot_database: Path,
) -> None:
    """Comprueba que recrear la estructura no elimina datos."""

    columns = [
        "fighter_id",
        "fighter_name",
        "weight_lbs",
    ]

    with closing(sqlite3.connect(snapshot_database)) as connection:
        before = read_previous_snapshot(
            connection,
            "raw_fighter",
            columns,
        )

        with connection:
            create_snapshot_table(
                connection,
                "raw_fighter",
                columns,
            )

        after = read_previous_snapshot(
            connection,
            "raw_fighter",
            columns,
        )

    pd.testing.assert_frame_equal(before, after)


@pytest.fixture
def cdc_scenario() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Genera un escenario con las cuatro operaciones CDC."""

    current = pd.DataFrame(
        [
            ("F001", "Fighter A", "155", "a" * 64),
            ("F002", "Fighter B", "175", "d" * 64),
            ("F004", "Fighter D", "205", "e" * 64),
        ],
        columns=[
            "fighter_id",
            "fighter_name",
            "weight_lbs",
            "row_hash",
        ],
    )

    changes = pd.DataFrame(
        [
            ("F001", "UNCHANGED", "a" * 64, "a" * 64),
            ("F002", "UPDATE", "b" * 64, "d" * 64),
            ("F003", "DELETE", "c" * 64, None),
            ("F004", "INSERT", None, "e" * 64),
        ],
        columns=[
            "record_id",
            "change_type",
            "previous_hash",
            "current_hash",
        ],
    )

    return current, changes


@pytest.fixture
def incremental_database(
    extracted_database: Path,
) -> Path:
    """Prepara una base con un snapshot anterior."""

    with closing(sqlite3.connect(extracted_database)) as connection, connection:
        connection.execute("BEGIN")

        create_snapshot_table(
            connection,
            "raw_fighter",
            [
                "fighter_id",
                "fighter_name",
                "weight_lbs",
            ],
        )

        connection.executemany(
            """
                INSERT INTO extracted_fighter
                VALUES (?, ?, ?, ?)
                """,
            [
                ("F001", "Fighter A", "155", "a" * 64),
                ("F002", "Fighter B", "170", "b" * 64),
                ("F003", "Fighter C", "185", "c" * 64),
            ],
        )

    return extracted_database


def test_get_raw_metadata(raw_database: Path) -> None:
    """Recupera únicamente la última ingesta exitosa."""

    with closing(sqlite3.connect(raw_database)) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE ingestion_metadata (
                    ingestion_id INTEGER PRIMARY KEY,
                    source_file TEXT,
                    target_table TEXT,
                    sha256 TEXT,
                    row_count INTEGER,
                    column_count INTEGER,
                    ingested_at TEXT,
                    status TEXT
                )
            """)

            connection.executemany(
                """
                INSERT INTO ingestion_metadata
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        1,
                        "fighter.csv",
                        "raw_fighter",
                        "a" * 64,
                        2,
                        4,
                        "2026-11-26T00:00:00+00:00",
                        "SUCCESS",
                    ),
                    (
                        2,
                        "fighter.csv",
                        "raw_fighter",
                        "b" * 64,
                        3,
                        4,
                        "2026-11-27T00:00:00+00:00",
                        "SUCCESS",
                    ),
                ],
            )

        metadata = get_raw_metadata(
            connection,
            "raw_fighter",
        )

        assert metadata["ingestion_id"] == 2
        assert metadata["row_count"] == 3
        assert metadata["column_count"] == 4
        assert metadata["sha256"] == "b" * 64

        with pytest.raises(ValueError):
            get_raw_metadata(connection, "raw_master")


def test_get_raw_metadata_invalid_table(
    raw_database: Path,
) -> None:
    """Rechaza tablas ajenas al contrato."""

    with (
        closing(sqlite3.connect(raw_database)) as connection,
        pytest.raises(ValueError),
    ):
        get_raw_metadata(connection, "invalid_table")


def test_register_extraction(
    extracted_database: Path,
) -> None:
    """Comprueba el registro de metadatos."""

    metadata = {
        "ingestion_id": 1,
        "sha256": "a" * 64,
        "row_count": 3,
    }

    counts = {
        "INSERT": 3,
        "UPDATE": 0,
        "DELETE": 0,
        "UNCHANGED": 0,
    }

    with closing(sqlite3.connect(extracted_database)) as connection:
        with connection:
            extraction_id = register_extraction(
                connection,
                "raw_fighter",
                metadata,
                0,
                3,
                counts,
            )

        result = connection.execute(
            """
            SELECT
                raw_ingestion_id,
                current_count,
                inserted_count,
                status
            FROM extraction_metadata
            WHERE extraction_id = ?
        """,
            (extraction_id,),
        ).fetchone()

        assert result == (1, 3, 3, "SUCCESS")


def test_register_extraction_invalid_counts(
    extracted_database: Path,
) -> None:
    """Rechaza conteos incompatibles con RAW."""

    metadata = {
        "ingestion_id": 1,
        "sha256": "a" * 64,
        "row_count": 3,
    }

    counts = {
        "INSERT": 2,
        "UPDATE": 0,
        "DELETE": 0,
        "UNCHANGED": 0,
    }

    with closing(sqlite3.connect(extracted_database)) as connection:
        with pytest.raises(ValueError):
            register_extraction(
                connection,
                "raw_fighter",
                metadata,
                0,
                2,
                counts,
            )

        assert (
            connection.execute("SELECT COUNT(*) FROM extraction_metadata").fetchone()[0]
            == 0
        )


def test_validate_cdc_output(
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    """Acepta una salida compatible con el contrato."""

    _, changes = cdc_scenario

    validate_cdc_output(changes)


@pytest.mark.parametrize(
    "invalid_case",
    [
        "missing_column",
        "duplicate_id",
        "invalid_operation",
        "null_id",
        "blank_id",
    ],
)
def test_validate_invalid_cdc_output(
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
    invalid_case: str,
) -> None:
    """Rechaza resultados CDC incompatibles."""

    _, changes = cdc_scenario

    changes = changes.copy()

    if invalid_case == "missing_column":
        changes = changes.drop(columns="current_hash")

    elif invalid_case == "duplicate_id":
        changes.loc[1, "record_id"] = "F001"

    elif invalid_case == "invalid_operation":
        changes.loc[0, "change_type"] = "INVALID"

    elif invalid_case == "null_id":
        changes.loc[0, "record_id"] = None

    elif invalid_case == "blank_id":
        changes.loc[0, "record_id"] = "   "

    with pytest.raises(ValueError):
        validate_cdc_output(changes)


def test_persist_cdc_changes(
    extracted_database: Path,
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    """Persiste exclusivamente los cambios efectivos."""

    _, changes = cdc_scenario

    metadata = {
        "ingestion_id": 2,
        "sha256": "f" * 64,
        "row_count": 3,
    }

    counts = {
        "INSERT": 1,
        "UPDATE": 1,
        "DELETE": 1,
        "UNCHANGED": 1,
    }

    with closing(sqlite3.connect(extracted_database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            extraction_id = register_extraction(
                connection,
                "raw_fighter",
                metadata,
                3,
                3,
                counts,
            )

            persisted = persist_cdc_changes(
                connection,
                extraction_id,
                changes,
            )

        history = connection.execute("""
            SELECT
                record_id,
                change_type,
                previous_hash,
                current_hash
            FROM cdc_changes
            ORDER BY record_id
        """).fetchall()

        assert persisted == 3

        assert history == [
            ("F002", "UPDATE", "b" * 64, "d" * 64),
            ("F003", "DELETE", "c" * 64, None),
            ("F004", "INSERT", None, "e" * 64),
        ]


def test_apply_snapshot_changes(
    incremental_database: Path,
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    """Aplica correctamente las cuatro operaciones CDC."""

    current, changes = cdc_scenario

    with closing(sqlite3.connect(incremental_database)) as connection:
        with connection:
            counts = apply_snapshot_changes(
                connection,
                "raw_fighter",
                current,
                changes,
            )

            validate_snapshot(
                connection,
                "raw_fighter",
                current,
            )

        assert counts == {
            "INSERT": 1,
            "UPDATE": 1,
            "DELETE": 1,
            "UNCHANGED": 1,
        }


def test_apply_snapshot_incorrect_previous_hash(
    incremental_database: Path,
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    """Rechaza modificaciones con hashes anteriores incorrectos."""

    current, changes = cdc_scenario

    changes = changes.copy()

    changes.loc[
        changes["record_id"] == "F002",
        "previous_hash",
    ] = "f" * 64

    with (
        closing(sqlite3.connect(incremental_database)) as connection,
        pytest.raises(RuntimeError),
        connection,
    ):
        apply_snapshot_changes(
            connection,
            "raw_fighter",
            current,
            changes,
        )


def test_validate_snapshot(
    snapshot_database: Path,
) -> None:
    """Acepta snapshots con contenido coincidente."""

    current = pd.DataFrame(
        [
            ("F001", "Fighter A", "155", "a" * 64),
        ],
        columns=[
            "fighter_id",
            "fighter_name",
            "weight_lbs",
            "row_hash",
        ],
    )

    with closing(sqlite3.connect(snapshot_database)) as connection:
        validate_snapshot(
            connection,
            "raw_fighter",
            current,
        )


@pytest.mark.parametrize(
    "column,value",
    [
        ("fighter_id", "F999"),
        ("fighter_name", "Modified Fighter"),
        ("weight_lbs", "200"),
        ("row_hash", "b" * 64),
    ],
)
def test_validate_snapshot_inconsistent_content(
    snapshot_database: Path,
    column: str,
    value: str,
) -> None:
    """Detecta diferencias aunque el conteo sea correcto."""

    current = pd.DataFrame(
        [
            ("F001", "Fighter A", "155", "a" * 64),
        ],
        columns=[
            "fighter_id",
            "fighter_name",
            "weight_lbs",
            "row_hash",
        ],
    )

    current.loc[0, column] = value

    with (
        closing(sqlite3.connect(snapshot_database)) as connection,
        pytest.raises(
            ValueError,
            match="Contenido inconsistente",
        ),
    ):
        validate_snapshot(
            connection,
            "raw_fighter",
            current,
        )


def test_validate_snapshot_inconsistent_count(
    snapshot_database: Path,
) -> None:
    """Detecta diferencias en el número de registros."""

    current = pd.DataFrame(
        columns=[
            "fighter_id",
            "fighter_name",
            "weight_lbs",
            "row_hash",
        ],
    )

    with (
        closing(sqlite3.connect(snapshot_database)) as connection,
        pytest.raises(
            ValueError,
            match="Conteo inconsistente",
        ),
    ):
        validate_snapshot(
            connection,
            "raw_fighter",
            current,
        )


def test_extraction_transaction_rollback(
    incremental_database: Path,
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    """Revierte metadatos, historial y snapshot ante un fallo."""

    current, changes = cdc_scenario

    metadata = {
        "ingestion_id": 2,
        "sha256": "f" * 64,
        "row_count": 3,
    }

    counts = {
        "INSERT": 1,
        "UPDATE": 1,
        "DELETE": 1,
        "UNCHANGED": 1,
    }

    columns = [
        "fighter_id",
        "fighter_name",
        "weight_lbs",
    ]

    with closing(sqlite3.connect(incremental_database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        before = read_previous_snapshot(
            connection,
            "raw_fighter",
            columns,
        )

        with (
            pytest.raises(
                ValueError,
                match="Contenido inconsistente",
            ),
            connection,
        ):
            connection.execute("BEGIN IMMEDIATE")

            extraction_id = register_extraction(
                connection,
                "raw_fighter",
                metadata,
                3,
                3,
                counts,
            )

            persist_cdc_changes(
                connection,
                extraction_id,
                changes,
            )

            apply_snapshot_changes(
                connection,
                "raw_fighter",
                current,
                changes,
            )

            invalid_expected = current.copy()

            invalid_expected.loc[0, "weight_lbs"] = "999"

            validate_snapshot(
                connection,
                "raw_fighter",
                invalid_expected,
            )

        after = read_previous_snapshot(
            connection,
            "raw_fighter",
            columns,
        )

        pd.testing.assert_frame_equal(before, after)

        assert (
            connection.execute("SELECT COUNT(*) FROM extraction_metadata").fetchone()[0]
            == 0
        )

        assert connection.execute("SELECT COUNT(*) FROM cdc_changes").fetchone()[0] == 0

        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)

        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.fixture
def complete_raw_database(tmp_path: Path) -> Path:
    """Prepara una base RAW con ambos datasets."""

    db_path = tmp_path / "complete_raw.db"

    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute("BEGIN")

        connection.execute("""
                CREATE TABLE raw_master (
                    fight_id TEXT,
                    r_fighter_id TEXT,
                    b_fighter_id TEXT
                )
            """)

        connection.execute("""
                CREATE TABLE raw_fighter (
                    fighter_id TEXT,
                    fighter_name TEXT,
                    weight_lbs TEXT
                )
            """)

        connection.execute("""
                CREATE TABLE ingestion_metadata (
                    ingestion_id INTEGER PRIMARY KEY,
                    source_file TEXT,
                    target_table TEXT,
                    sha256 TEXT,
                    row_count INTEGER,
                    column_count INTEGER,
                    ingested_at TEXT,
                    status TEXT
                )
            """)

        connection.executemany(
            "INSERT INTO raw_master VALUES (?, ?, ?)",
            [
                ("M001", "F001", "F002"),
                ("M002", "F002", "F003"),
            ],
        )

        connection.executemany(
            "INSERT INTO raw_fighter VALUES (?, ?, ?)",
            [
                ("F001", "Fighter A", "155"),
                ("F002", "Fighter B", "170"),
                ("F003", "Fighter C", "185"),
            ],
        )

        connection.executemany(
            """
                INSERT INTO ingestion_metadata
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
            [
                (
                    1,
                    "master.csv",
                    "raw_master",
                    "a" * 64,
                    2,
                    3,
                    "2026-11-27T00:00:00+00:00",
                    "SUCCESS",
                ),
                (
                    2,
                    "fighter.csv",
                    "raw_fighter",
                    "b" * 64,
                    3,
                    3,
                    "2026-11-27T00:00:00+00:00",
                    "SUCCESS",
                ),
            ],
        )

    return db_path


def fake_hash_function(
    dataframe: pd.DataFrame,
    primary_key: str,
) -> pd.DataFrame:
    """Simula la generación de hashes para primera carga."""

    result = dataframe.copy()

    result["row_hash"] = result[primary_key].map(
        lambda value: hashlib.sha256(value.encode("utf-8")).hexdigest()
    )

    return result


def fake_cdc_function(
    previous: pd.DataFrame,
    current: pd.DataFrame,
    primary_key: str,
) -> pd.DataFrame:
    """Simula las operaciones CDC de primera carga."""

    if not previous.empty:
        raise ValueError("La simulación solo admite primera extracción")

    records = [
        (
            record_id,
            "INSERT",
            None,
            row_hash,
        )
        for record_id, row_hash in zip(
            current[primary_key],
            current["row_hash"],
            strict=True,
        )
    ]

    return pd.DataFrame(
        records,
        columns=[
            "record_id",
            "change_type",
            "previous_hash",
            "current_hash",
        ],
    )


def test_read_raw_datasets(
    complete_raw_database: Path,
) -> None:
    """Recupera ambos datasets y sus metadatos."""

    datasets = read_raw_datasets(complete_raw_database)

    assert set(datasets) == {
        "raw_master",
        "raw_fighter",
    }

    master, master_metadata = datasets["raw_master"]
    fighter, fighter_metadata = datasets["raw_fighter"]

    assert master.shape == (2, 3)
    assert fighter.shape == (3, 3)

    assert master_metadata["ingestion_id"] == 1
    assert fighter_metadata["ingestion_id"] == 2

    assert master_metadata["row_count"] == 2
    assert fighter_metadata["row_count"] == 3


@pytest.mark.parametrize(
    "column",
    ["row_count", "column_count"],
)
def test_read_raw_datasets_inconsistent_metadata(
    complete_raw_database: Path,
    column: str,
) -> None:
    """Rechaza metadatos incompatibles con los datos."""

    with closing(sqlite3.connect(complete_raw_database)) as connection, connection:
        connection.execute(
            f"""
                UPDATE ingestion_metadata
                SET {column} = 999
                WHERE target_table = 'raw_fighter'
                """
        )

    with pytest.raises(ValueError):
        read_raw_datasets(complete_raw_database)


def test_validate_change_set(
    incremental_database: Path,
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    """Acepta un conjunto completo y correcto de cambios."""

    current, changes = cdc_scenario

    with closing(sqlite3.connect(incremental_database)) as connection:
        previous = read_previous_snapshot(
            connection,
            "raw_fighter",
            [
                "fighter_id",
                "fighter_name",
                "weight_lbs",
            ],
        )

    counts = validate_change_set(
        previous,
        current,
        changes,
        "fighter_id",
    )

    assert counts == {
        "INSERT": 1,
        "UPDATE": 1,
        "DELETE": 1,
        "UNCHANGED": 1,
    }


@pytest.mark.parametrize(
    "invalid_case",
    [
        "missing_record",
        "incorrect_operation",
        "incorrect_hash",
    ],
)
def test_validate_change_set_invalid(
    incremental_database: Path,
    cdc_scenario: tuple[pd.DataFrame, pd.DataFrame],
    invalid_case: str,
) -> None:
    """Rechaza conjuntos de cambios inconsistentes."""

    current, changes = cdc_scenario

    changes = changes.copy()

    with closing(sqlite3.connect(incremental_database)) as connection:
        previous = read_previous_snapshot(
            connection,
            "raw_fighter",
            [
                "fighter_id",
                "fighter_name",
                "weight_lbs",
            ],
        )

    if invalid_case == "missing_record":
        changes = changes.iloc[:-1].copy()

    elif invalid_case == "incorrect_operation":
        changes.loc[1, "change_type"] = "UNCHANGED"

    elif invalid_case == "incorrect_hash":
        changes.loc[1, "previous_hash"] = "f" * 64

    with pytest.raises(ValueError):
        validate_change_set(
            previous,
            current,
            changes,
            "fighter_id",
        )


def test_run_extraction_first_load(
    complete_raw_database: Path,
    tmp_path: Path,
) -> None:
    """Ejecuta correctamente la primera extracción."""

    extracted_db = tmp_path / "extracted.db"

    results = run_extraction(
        raw_db=complete_raw_database,
        extracted_db=extracted_db,
        hash_function=fake_hash_function,
        cdc_function=fake_cdc_function,
    )

    assert len(results) == 2

    assert results[0]["inserted_count"] == 2
    assert results[1]["inserted_count"] == 3

    assert all(result["status"] == "SUCCESS" for result in results)

    with closing(sqlite3.connect(extracted_db)) as connection:
        expected_counts = {
            "extracted_master": 2,
            "extracted_fighter": 3,
            "extraction_metadata": 2,
            "cdc_changes": 5,
        }

        for table, expected in expected_counts.items():
            actual = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

            assert actual == expected

        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)

        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_run_extraction_global_rollback(
    complete_raw_database: Path,
    tmp_path: Path,
) -> None:
    """Revierte ambos datasets cuando falla el segundo."""

    extracted_db = tmp_path / "rollback.db"

    processed_datasets = []

    def failing_cdc_function(
        previous: pd.DataFrame,
        current: pd.DataFrame,
        primary_key: str,
    ) -> pd.DataFrame:

        processed_datasets.append(primary_key)

        if primary_key == "fighter_id":
            raise RuntimeError("Fallo intencional durante fighter")

        return fake_cdc_function(
            previous,
            current,
            primary_key,
        )

    with pytest.raises(
        RuntimeError,
        match="Fallo intencional durante fighter",
    ):
        run_extraction(
            raw_db=complete_raw_database,
            extracted_db=extracted_db,
            hash_function=fake_hash_function,
            cdc_function=failing_cdc_function,
        )

    assert processed_datasets == [
        "fight_id",
        "fighter_id",
    ]

    with closing(sqlite3.connect(extracted_db)) as connection:
        assert not snapshot_exists(
            connection,
            "extracted_master",
        )

        assert not snapshot_exists(
            connection,
            "extracted_fighter",
        )

        assert (
            connection.execute("SELECT COUNT(*) FROM extraction_metadata").fetchone()[0]
            == 0
        )

        assert connection.execute("SELECT COUNT(*) FROM cdc_changes").fetchone()[0] == 0

        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)

        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_run_extraction_same_database(
    complete_raw_database: Path,
) -> None:
    """Impide utilizar RAW como destino de extracción."""

    with pytest.raises(
        ValueError,
        match="bases de datos independientes",
    ):
        run_extraction(
            raw_db=complete_raw_database,
            extracted_db=complete_raw_database,
            hash_function=fake_hash_function,
            cdc_function=fake_cdc_function,
        )

    with closing(sqlite3.connect(complete_raw_database)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM raw_master").fetchone()[0] == 2

        assert connection.execute("SELECT COUNT(*) FROM raw_fighter").fetchone()[0] == 3

        assert not snapshot_exists(
            connection,
            "extracted_master",
        )
