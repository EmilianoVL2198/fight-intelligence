"""Infraestructura de extracción de datos desde la capa RAW."""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from Utilidades.config import EXTRACTED_DB, RAW_DB
from Utilidades.ingestion import quote_identifier

DATASET_CONFIG = {
    "raw_master": {
        "target_table": "extracted_master",
        "primary_key": "fight_id",
    },
    "raw_fighter": {
        "target_table": "extracted_fighter",
        "primary_key": "fighter_id",
    },
}


CDC_COLUMNS = (
    "record_id",
    "change_type",
    "previous_hash",
    "current_hash",
)

CDC_OPERATIONS = frozenset(
    {
        "INSERT",
        "UPDATE",
        "DELETE",
        "UNCHANGED",
    }
)


HashFunction = Callable[
    [pd.DataFrame, str],
    pd.DataFrame,
]

CDCFunction = Callable[
    [pd.DataFrame, pd.DataFrame, str],
    pd.DataFrame,
]


def read_raw_table(
    db_path: Path,
    table_name: str,
) -> pd.DataFrame:
    """Lee una tabla RAW sin modificar la base de datos."""

    if table_name not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {table_name}")

    if not db_path.is_file():
        raise FileNotFoundError(f"No existe la base de datos: {db_path}")

    database_uri = f"{db_path.resolve().as_uri()}?mode=ro"

    with closing(sqlite3.connect(database_uri, uri=True)) as connection:
        dataframe = pd.read_sql_query(
            f'SELECT * FROM "{table_name}"',
            connection,
        )

    return dataframe


def initialize_extracted_database(
    db_path: Path,
) -> None:
    """Inicializa las tablas de control de EXTRACTED."""

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            connection.execute("BEGIN")

            connection.execute("""
                CREATE TABLE IF NOT EXISTS extraction_metadata (
                    extraction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_table TEXT NOT NULL,
                    target_table TEXT NOT NULL,
                    raw_ingestion_id INTEGER NOT NULL,
                    source_sha256 TEXT NOT NULL,

                    previous_count INTEGER NOT NULL
                        CHECK (previous_count >= 0),

                    current_count INTEGER NOT NULL
                        CHECK (current_count >= 0),

                    inserted_count INTEGER NOT NULL
                        CHECK (inserted_count >= 0),

                    updated_count INTEGER NOT NULL
                        CHECK (updated_count >= 0),

                    deleted_count INTEGER NOT NULL
                        CHECK (deleted_count >= 0),

                    unchanged_count INTEGER NOT NULL
                        CHECK (unchanged_count >= 0),

                    extracted_at TEXT NOT NULL,

                    status TEXT NOT NULL
                        CHECK (status = 'SUCCESS'),

                    CHECK (
                        current_count =
                        previous_count
                        + inserted_count
                        - deleted_count
                    ),

                    CHECK (
                        current_count =
                        inserted_count
                        + updated_count
                        + unchanged_count
                    )
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS cdc_changes (
                    change_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    extraction_id INTEGER NOT NULL,

                    record_id TEXT NOT NULL,

                    change_type TEXT NOT NULL
                        CHECK (
                            change_type IN (
                                'INSERT', 'UPDATE', 'DELETE'
                            )
                        ),

                    previous_hash TEXT,
                    current_hash TEXT,

                    FOREIGN KEY (extraction_id)
                        REFERENCES extraction_metadata(extraction_id),

                    UNIQUE (extraction_id, record_id),

                    CHECK (
                        (
                            change_type = 'INSERT'
                            AND previous_hash IS NULL
                            AND current_hash IS NOT NULL
                        )
                        OR
                        (
                            change_type = 'UPDATE'
                            AND previous_hash IS NOT NULL
                            AND current_hash IS NOT NULL
                            AND previous_hash <> current_hash
                        )
                        OR
                        (
                            change_type = 'DELETE'
                            AND previous_hash IS NOT NULL
                            AND current_hash IS NULL
                        )
                    )
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_extraction_source
                ON extraction_metadata (
                    source_table,
                    extraction_id DESC
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_cdc_record
                ON cdc_changes (record_id)
            """)


def snapshot_exists(
    connection: sqlite3.Connection,
    table_name: str,
) -> bool:
    """Comprueba si existe una tabla de snapshot."""

    if table_name not in (
        "extracted_master",
        "extracted_fighter",
    ):
        raise ValueError(f"Tabla EXTRACTED no permitida: {table_name}")

    result = connection.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type = 'table'
        AND name = ?
        """,
        (table_name,),
    ).fetchone()

    return result is not None


def create_snapshot_table(
    connection: sqlite3.Connection,
    source_table: str,
    columns: list[str],
) -> None:
    """Crea una tabla de snapshot a partir del esquema RAW."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    config = DATASET_CONFIG[source_table]

    target_table = config["target_table"]
    primary_key = config["primary_key"]

    if primary_key not in columns:
        raise ValueError(f"Llave natural ausente: {primary_key}")

    if len(columns) != len({c.casefold() for c in columns}):
        raise ValueError("Existen columnas duplicadas")

    if any(not column.strip() for column in columns):
        raise ValueError("Existen nombres de columnas vacíos")

    if any(c.casefold() == "row_hash" for c in columns):
        raise ValueError("row_hash es una columna técnica reservada")

    definitions = []

    for column in columns:
        identifier = quote_identifier(column)

        if column == primary_key:
            definitions.append(
                f"{identifier} TEXT NOT NULL PRIMARY KEY "
                f"CHECK (length(trim({identifier})) > 0)"
            )
        else:
            definitions.append(f"{identifier} TEXT NOT NULL")

    definitions.append("row_hash TEXT NOT NULL CHECK (length(row_hash) = 64)")

    table_identifier = quote_identifier(target_table)

    sql = f"CREATE TABLE IF NOT EXISTS {table_identifier} ({', '.join(definitions)})"

    connection.execute(sql)


def read_previous_snapshot(
    connection: sqlite3.Connection,
    source_table: str,
    columns: list[str],
) -> pd.DataFrame:
    """Recupera el snapshot anterior o genera uno vacío."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    target_table = DATASET_CONFIG[source_table]["target_table"]

    expected_columns = [*columns, "row_hash"]

    if not snapshot_exists(connection, target_table):
        return pd.DataFrame(
            columns=expected_columns,
            dtype=str,
        )

    identifier = quote_identifier(target_table)

    dataframe = pd.read_sql_query(
        f"SELECT * FROM {identifier}",
        connection,
    )

    if len(dataframe.columns) != len(expected_columns) or set(dataframe.columns) != set(
        expected_columns
    ):
        raise ValueError(f"Esquema incompatible en {target_table}")

    return dataframe[expected_columns]


def get_raw_metadata(
    connection: sqlite3.Connection,
    source_table: str,
) -> dict[str, str | int]:
    """Recupera los metadatos de la última ingesta exitosa."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    cursor = connection.execute(
        """
        SELECT
            ingestion_id,
            source_file,
            sha256,
            row_count,
            column_count,
            ingested_at
        FROM ingestion_metadata
        WHERE target_table = ?
        AND status = 'SUCCESS'
        ORDER BY ingestion_id DESC
        LIMIT 1
        """,
        (source_table,),
    )

    result = cursor.fetchone()

    if result is None:
        raise ValueError(f"No existen metadatos RAW para {source_table}")

    columns = [description[0] for description in cursor.description]

    return dict(zip(columns, result, strict=True))


def register_extraction(
    connection: sqlite3.Connection,
    source_table: str,
    raw_metadata: dict[str, str | int],
    previous_count: int,
    current_count: int,
    change_counts: dict[str, int],
) -> int:
    """Registra los metadatos de una extracción."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    expected_operations = {
        "INSERT",
        "UPDATE",
        "DELETE",
        "UNCHANGED",
    }

    if set(change_counts) != expected_operations:
        raise ValueError("Conteos CDC incompletos o inválidos")

    if any(type(count) is not int or count < 0 for count in change_counts.values()):
        raise ValueError("Los conteos CDC deben ser enteros no negativos")

    if current_count != raw_metadata["row_count"]:
        raise ValueError("El conteo actual no coincide con RAW")

    target_table = DATASET_CONFIG[source_table]["target_table"]

    extracted_at = datetime.now(UTC).isoformat()

    cursor = connection.execute(
        """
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
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            source_table,
            target_table,
            raw_metadata["ingestion_id"],
            raw_metadata["sha256"],
            previous_count,
            current_count,
            change_counts["INSERT"],
            change_counts["UPDATE"],
            change_counts["DELETE"],
            change_counts["UNCHANGED"],
            extracted_at,
            "SUCCESS",
        ),
    )

    extraction_id = cursor.lastrowid

    if extraction_id is None:
        raise RuntimeError("No se pudo recuperar el ID de extracción")

    return extraction_id


def validate_cdc_output(
    changes: pd.DataFrame,
) -> None:
    """Valida la estructura del resultado del motor CDC."""

    if tuple(changes.columns) != CDC_COLUMNS:
        raise ValueError("El resultado CDC tiene columnas incompatibles")

    if changes["record_id"].isna().any():
        raise ValueError("El resultado CDC contiene identificadores nulos")

    if not all(
        isinstance(value, str) and value.strip() for value in changes["record_id"]
    ):
        raise ValueError("El resultado CDC contiene identificadores inválidos")

    if changes["record_id"].duplicated().any():
        raise ValueError("El resultado CDC contiene identificadores duplicados")

    if not changes["change_type"].isin(CDC_OPERATIONS).all():
        raise ValueError("El resultado CDC contiene operaciones inválidas")


def persist_cdc_changes(
    connection: sqlite3.Connection,
    extraction_id: int,
    changes: pd.DataFrame,
) -> int:
    """Almacena los cambios efectivos de una extracción."""

    validate_cdc_output(changes)

    effective_changes = changes.loc[changes["change_type"] != "UNCHANGED"]

    records = []

    for row in effective_changes.itertuples(
        index=False,
        name=None,
    ):
        record_id, change_type, previous_hash, current_hash = row

        records.append(
            (
                extraction_id,
                record_id,
                change_type,
                None if pd.isna(previous_hash) else previous_hash,
                None if pd.isna(current_hash) else current_hash,
            )
        )

    connection.executemany(
        """
        INSERT INTO cdc_changes (
            extraction_id,
            record_id,
            change_type,
            previous_hash,
            current_hash
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        records,
    )

    return len(records)


def apply_snapshot_changes(
    connection: sqlite3.Connection,
    source_table: str,
    current: pd.DataFrame,
    changes: pd.DataFrame,
) -> dict[str, int]:
    """Aplica los cambios CDC sobre el snapshot vigente."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    validate_cdc_output(changes)

    config = DATASET_CONFIG[source_table]

    target_table = config["target_table"]
    primary_key = config["primary_key"]

    if not snapshot_exists(connection, target_table):
        raise ValueError(f"No existe el snapshot: {target_table}")

    if not current.columns.is_unique:
        raise ValueError("El snapshot actual contiene columnas duplicadas")

    if primary_key not in current.columns:
        raise ValueError(f"Llave natural ausente: {primary_key}")

    if "row_hash" not in current.columns:
        raise ValueError("El snapshot actual no contiene row_hash")

    if current[primary_key].duplicated().any():
        raise ValueError("El snapshot actual contiene llaves duplicadas")

    table_identifier = quote_identifier(target_table)
    key_identifier = quote_identifier(primary_key)

    columns = current.columns.tolist()

    column_identifiers = [quote_identifier(column) for column in columns]

    placeholders = ", ".join("?" for _ in columns)

    insert_sql = (
        f"INSERT INTO {table_identifier} "
        f"({', '.join(column_identifiers)}) "
        f"VALUES ({placeholders})"
    )

    update_columns = [column for column in columns if column != primary_key]

    assignments = ", ".join(
        f"{quote_identifier(column)} = ?" for column in update_columns
    )

    update_sql = (
        f"UPDATE {table_identifier} "
        f"SET {assignments} "
        f"WHERE {key_identifier} = ? "
        "AND row_hash = ?"
    )

    delete_sql = (
        f"DELETE FROM {table_identifier} WHERE {key_identifier} = ? AND row_hash = ?"
    )

    current_records = current.set_index(primary_key, drop=False).to_dict(orient="index")

    counts = {
        "INSERT": 0,
        "UPDATE": 0,
        "DELETE": 0,
        "UNCHANGED": 0,
    }

    for change in changes.itertuples(index=False):
        record_id = change.record_id
        operation = change.change_type

        if operation in {
            "INSERT",
            "UPDATE",
            "UNCHANGED",
        }:
            if record_id not in current_records:
                raise ValueError(f"Registro actual inexistente: {record_id}")

            record = current_records[record_id]

            if record["row_hash"] != change.current_hash:
                raise ValueError(f"Hash actual inconsistente: {record_id}")

        if operation == "INSERT":
            cursor = connection.execute(
                insert_sql,
                tuple(record[column] for column in columns),
            )

        elif operation == "UPDATE":
            values = tuple(record[column] for column in update_columns)

            cursor = connection.execute(
                update_sql,
                (
                    *values,
                    record_id,
                    change.previous_hash,
                ),
            )

        elif operation == "DELETE":
            if record_id in current_records:
                raise ValueError(f"El registro eliminado aún existe: {record_id}")

            cursor = connection.execute(
                delete_sql,
                (
                    record_id,
                    change.previous_hash,
                ),
            )

        else:
            counts["UNCHANGED"] += 1
            continue

        if cursor.rowcount != 1:
            raise RuntimeError(
                f"No se pudo aplicar {operation} al registro {record_id}"
            )

        counts[operation] += 1

    return counts


def validate_snapshot(
    connection: sqlite3.Connection,
    source_table: str,
    current: pd.DataFrame,
) -> None:
    """Comprueba que el snapshot persistido coincide con el actual."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    config = DATASET_CONFIG[source_table]

    primary_key = config["primary_key"]
    target_table = config["target_table"]

    if not snapshot_exists(connection, target_table):
        raise ValueError(f"No existe el snapshot: {target_table}")

    if not current.columns.is_unique:
        raise ValueError("El snapshot actual contiene columnas duplicadas")

    if primary_key not in current.columns:
        raise ValueError(f"Llave natural ausente: {primary_key}")

    if "row_hash" not in current.columns:
        raise ValueError("El snapshot actual no contiene row_hash")

    columns = [column for column in current.columns if column != "row_hash"]

    persisted = read_previous_snapshot(
        connection,
        source_table,
        columns,
    )

    if len(persisted) != len(current):
        raise ValueError(
            f"Conteo inconsistente en {target_table}: "
            f"esperado={len(current)}, "
            f"persistido={len(persisted)}"
        )

    expected = (
        current[[*columns, "row_hash"]].sort_values(primary_key).reset_index(drop=True)
    )

    actual = (
        persisted[[*columns, "row_hash"]]
        .sort_values(primary_key)
        .reset_index(drop=True)
    )

    try:
        pd.testing.assert_frame_equal(
            actual,
            expected,
            check_dtype=False,
            check_exact=True,
        )

    except AssertionError as error:
        raise ValueError(f"Contenido inconsistente en {target_table}") from error


def read_raw_datasets(
    db_path: Path,
) -> dict[
    str,
    tuple[pd.DataFrame, dict[str, str | int]],
]:
    """Recupera los datasets RAW mediante una lectura consistente."""

    if not db_path.is_file():
        raise FileNotFoundError(f"No existe la base de datos: {db_path}")

    database_uri = f"{db_path.resolve().as_uri()}?mode=ro"

    datasets = {}

    with closing(sqlite3.connect(database_uri, uri=True)) as connection, connection:
        connection.execute("BEGIN")

        for source_table in DATASET_CONFIG:
            identifier = quote_identifier(source_table)

            dataframe = pd.read_sql_query(
                f"SELECT * FROM {identifier}",
                connection,
            )

            metadata = get_raw_metadata(
                connection,
                source_table,
            )

            if len(dataframe) != metadata["row_count"]:
                raise ValueError(f"Conteo RAW inconsistente: {source_table}")

            if len(dataframe.columns) != metadata["column_count"]:
                raise ValueError(f"Esquema RAW inconsistente: {source_table}")

            if any(column.casefold() == "row_hash" for column in dataframe.columns):
                raise ValueError("RAW contiene una columna técnica reservada: row_hash")

            datasets[source_table] = (
                dataframe,
                metadata,
            )

    return datasets


def validate_change_set(
    previous: pd.DataFrame,
    current: pd.DataFrame,
    changes: pd.DataFrame,
    primary_key: str,
) -> dict[str, int]:
    """Valida la correspondencia entre snapshots y operaciones CDC."""

    validate_cdc_output(changes)

    previous_hashes = dict(
        zip(
            previous[primary_key],
            previous["row_hash"],
            strict=True,
        )
    )

    current_hashes = dict(
        zip(
            current[primary_key],
            current["row_hash"],
            strict=True,
        )
    )

    expected_ids = previous_hashes.keys() | current_hashes.keys()

    received_ids = set(changes["record_id"])

    if expected_ids != received_ids:
        raise ValueError(
            "El resultado CDC no cubre todos los identificadores esperados"
        )

    counts = {
        "INSERT": 0,
        "UPDATE": 0,
        "DELETE": 0,
        "UNCHANGED": 0,
    }

    for change in changes.itertuples(index=False):
        record_id = change.record_id

        old_hash = previous_hashes.get(record_id)
        new_hash = current_hashes.get(record_id)

        received_previous = (
            None if pd.isna(change.previous_hash) else change.previous_hash
        )

        received_current = None if pd.isna(change.current_hash) else change.current_hash

        if received_previous != old_hash or received_current != new_hash:
            raise ValueError(f"Hashes CDC inconsistentes: {record_id}")

        if record_id not in previous_hashes:
            expected_operation = "INSERT"

        elif record_id not in current_hashes:
            expected_operation = "DELETE"

        elif old_hash != new_hash:
            expected_operation = "UPDATE"

        else:
            expected_operation = "UNCHANGED"

        if change.change_type != expected_operation:
            raise ValueError(f"Operación CDC inconsistente: {record_id}")

        counts[change.change_type] += 1

    if len(current) != (len(previous) + counts["INSERT"] - counts["DELETE"]):
        raise ValueError("Los conteos CDC son inconsistentes")

    return counts


def extract_dataset(
    connection: sqlite3.Connection,
    source_table: str,
    dataframe: pd.DataFrame,
    raw_metadata: dict[str, str | int],
    hash_function: HashFunction,
    cdc_function: CDCFunction,
    *,
    allow_empty: bool = False,
) -> dict[str, str | int]:
    """Ejecuta la extracción incremental de un dataset."""

    if source_table not in DATASET_CONFIG:
        raise ValueError(f"Tabla RAW no permitida: {source_table}")

    config = DATASET_CONFIG[source_table]

    primary_key = config["primary_key"]
    target_table = config["target_table"]

    columns = dataframe.columns.tolist()

    if any(column.casefold() == "row_hash" for column in columns):
        raise ValueError("RAW contiene una columna técnica reservada")

    previous = read_previous_snapshot(
        connection,
        source_table,
        columns,
    )

    if dataframe.empty and not previous.empty and not allow_empty:
        raise ValueError(f"Eliminación total no autorizada: {source_table}")

    current = hash_function(
        dataframe,
        primary_key,
    )

    if list(current.columns) != [*columns, "row_hash"]:
        raise ValueError("Esquema generado por CDC incompatible")

    pd.testing.assert_frame_equal(
        dataframe,
        current[columns],
        check_dtype=False,
        check_exact=True,
    )

    previous_rehashed = hash_function(
        previous,
        primary_key,
    )

    validate_previous = (
        previous["row_hash"].tolist() == previous_rehashed["row_hash"].tolist()
    )

    if not validate_previous:
        raise ValueError(f"Integridad de hashes comprometida: {target_table}")

    changes = cdc_function(
        previous,
        current,
        primary_key,
    )

    counts = validate_change_set(
        previous,
        current,
        changes,
        primary_key,
    )

    create_snapshot_table(
        connection,
        source_table,
        columns,
    )

    extraction_id = register_extraction(
        connection,
        source_table,
        raw_metadata,
        len(previous),
        len(current),
        counts,
    )

    persisted = persist_cdc_changes(
        connection,
        extraction_id,
        changes,
    )

    expected_changes = counts["INSERT"] + counts["UPDATE"] + counts["DELETE"]

    if persisted != expected_changes:
        raise RuntimeError("Conteo de historial CDC inconsistente")

    applied = apply_snapshot_changes(
        connection,
        source_table,
        current,
        changes,
    )

    if applied != counts:
        raise RuntimeError("Conteo de operaciones aplicadas inconsistente")

    validate_snapshot(
        connection,
        source_table,
        current,
    )

    return {
        "extraction_id": extraction_id,
        "source_table": source_table,
        "target_table": target_table,
        "raw_ingestion_id": raw_metadata["ingestion_id"],
        "source_sha256": raw_metadata["sha256"],
        "previous_count": len(previous),
        "current_count": len(current),
        "inserted_count": counts["INSERT"],
        "updated_count": counts["UPDATE"],
        "deleted_count": counts["DELETE"],
        "unchanged_count": counts["UNCHANGED"],
        "effective_changes": persisted,
        "status": "SUCCESS",
    }


def run_extraction(
    raw_db: Path = RAW_DB,
    extracted_db: Path = EXTRACTED_DB,
    *,
    hash_function: HashFunction | None = None,
    cdc_function: CDCFunction | None = None,
    allow_empty: bool = False,
) -> list[dict[str, str | int]]:
    """Ejecuta la extracción transaccional de ambos datasets."""

    if raw_db.resolve() == extracted_db.resolve():
        raise ValueError("RAW y EXTRACTED deben utilizar bases de datos independientes")

    if hash_function is None or cdc_function is None:
        from Utilidades.cdc import (
            add_row_hashes,
            detect_changes,
        )

        if hash_function is None:
            hash_function = add_row_hashes

        if cdc_function is None:
            cdc_function = detect_changes

    initialize_extracted_database(extracted_db)

    results = []

    with closing(sqlite3.connect(extracted_db)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            connection.execute("BEGIN IMMEDIATE")

            datasets = read_raw_datasets(raw_db)

            for source_table in DATASET_CONFIG:
                dataframe, metadata = datasets[source_table]

                result = extract_dataset(
                    connection,
                    source_table,
                    dataframe,
                    metadata,
                    hash_function,
                    cdc_function,
                    allow_empty=allow_empty,
                )

                results.append(result)

            foreign_key_errors = connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            if foreign_key_errors:
                raise RuntimeError(
                    "EXTRACTED contiene errores de integridad referencial"
                )

    return results
