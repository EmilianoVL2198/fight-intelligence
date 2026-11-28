"""Funciones para la ingesta de datos en la capa RAW."""

import csv
import hashlib
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from Utilidades.config import (
    FIGHTER_CSV,
    MASTER_CSV,
    RAW_DB,
)


def calculate_sha256(file_path: Path) -> str:
    """Calcula la huella SHA-256 de un archivo."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def validate_csv_structure(file_path: Path) -> None:
    """Valida la estructura original de un archivo CSV."""

    with file_path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file:
        reader = csv.reader(file, strict=True)

        headers = next(reader, None)

        if not headers:
            raise ValueError("El archivo CSV no tiene encabezados.")

        if any(not header.strip() for header in headers):
            raise ValueError("Existen encabezados vacíos.")

        if len(headers) != len(set(headers)):
            raise ValueError("Existen encabezados duplicados.")

        expected_columns = len(headers)

        for row in reader:
            if len(row) != expected_columns:
                raise ValueError(
                    f"Estructura incorrecta en la línea "
                    f"{reader.line_num}: se esperaban "
                    f"{expected_columns} campos y se "
                    f"encontraron {len(row)}."
                )


def read_raw_csv(file_path: Path) -> pd.DataFrame:
    """Lee un CSV preservando sus valores como texto."""

    if not file_path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {file_path}")

    validate_csv_structure(file_path)

    return pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False,
        na_filter=False,
        encoding="utf-8",
        on_bad_lines="error",
        skip_blank_lines=False,
    )


def get_file_metadata(
    file_path: Path,
    dataframe: pd.DataFrame,
) -> dict[str, str | int]:
    """Obtiene los metadatos de una fuente original."""

    return {
        "source_file": file_path.name,
        "sha256": calculate_sha256(file_path),
        "size_bytes": file_path.stat().st_size,
        "row_count": len(dataframe),
        "column_count": len(dataframe.columns),
        "inspected_at": datetime.now(UTC).isoformat(),
    }


def initialize_database(db_path: Path) -> None:
    """Inicializa la base de datos y la tabla de metadatos RAW."""

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute("""
                CREATE TABLE IF NOT EXISTS ingestion_metadata (
                    ingestion_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_file TEXT NOT NULL,
                    target_table TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    row_count INTEGER NOT NULL,
                    column_count INTEGER NOT NULL,
                    ingested_at TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK (status = 'SUCCESS')
                )
            """)

        connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_ingestion_target
                ON ingestion_metadata (
                    target_table,
                    ingestion_id DESC
                )
            """)


# Función para verificar si un archivo ya ha sido procesado
def is_already_ingested(
    connection: sqlite3.Connection,
    target_table: str,
    sha256: str,
) -> bool:
    """Comprueba si la versión actual coincide con el archivo."""

    table_exists = connection.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type = 'table'
          AND name = ?
        """,
        (target_table,),
    ).fetchone()

    if table_exists is None:
        return False

    latest_ingestion = connection.execute(
        """
        SELECT sha256
        FROM ingestion_metadata
        WHERE target_table = ?
          AND status = 'SUCCESS'
        ORDER BY ingestion_id DESC
        LIMIT 1
        """,
        (target_table,),
    ).fetchone()

    return latest_ingestion is not None and latest_ingestion[0] == sha256


def quote_identifier(identifier: str) -> str:
    """Protege los identificadores utilizados en SQLite."""

    return '"' + identifier.replace('"', '""') + '"'


def validate_ingestion(
    connection: sqlite3.Connection,
    target_table: str,
    dataframe: pd.DataFrame,
) -> None:
    """Valida la estructura y el contenido de una tabla RAW."""

    table = quote_identifier(target_table)

    row_count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    columns = connection.execute(f"PRAGMA table_info({table})").fetchall()

    actual_columns = [column[1] for column in columns]
    expected_columns = list(dataframe.columns)

    if row_count != len(dataframe):
        raise ValueError(f"Cantidad incorrecta de registros en {target_table}")

    if actual_columns != expected_columns:
        raise ValueError(f"Estructura incorrecta en {target_table}")

    if any(column[2] != "TEXT" for column in columns):
        raise ValueError(f"Tipos incorrectos en {target_table}")

    stored_rows = connection.execute(f"SELECT * FROM {table} ORDER BY rowid")

    expected_rows = dataframe.itertuples(
        index=False,
        name=None,
    )

    for stored, expected in zip(
        stored_rows,
        expected_rows,
        strict=True,
    ):
        if stored != expected:
            raise ValueError(f"Contenido diferente en {target_table}")


def ingest_dataset(
    db_path: Path,
    file_path: Path,
    target_table: str,
) -> dict[str, str | int]:
    """Ingiere un dataset RAW mediante una transacción."""

    if target_table not in {"raw_master", "raw_fighter"}:
        raise ValueError(f"Tabla RAW no permitida: {target_table}")

    initial_hash = calculate_sha256(file_path)

    dataframe = read_raw_csv(file_path)
    metadata = get_file_metadata(file_path, dataframe)

    if initial_hash != metadata["sha256"]:
        raise RuntimeError("El archivo cambió durante su lectura.")

    initialize_database(db_path)

    table = quote_identifier(target_table)

    with closing(sqlite3.connect(db_path)) as connection:
        try:
            connection.execute("BEGIN IMMEDIATE")

            if is_already_ingested(
                connection,
                target_table,
                initial_hash,
            ):
                validate_ingestion(
                    connection,
                    target_table,
                    dataframe,
                )

                connection.commit()

                return {
                    **metadata,
                    "target_table": target_table,
                    "status": "SKIPPED",
                }

            connection.execute(f"DROP TABLE IF EXISTS {table}")

            columns = ", ".join(
                f"{quote_identifier(column)} TEXT" for column in dataframe.columns
            )

            connection.execute(f"CREATE TABLE {table} ({columns})")

            placeholders = ", ".join("?" for _ in dataframe.columns)

            connection.executemany(
                f"INSERT INTO {table} VALUES ({placeholders})",
                dataframe.itertuples(
                    index=False,
                    name=None,
                ),
            )

            validate_ingestion(
                connection,
                target_table,
                dataframe,
            )

            ingested_at = datetime.now(UTC).isoformat()

            connection.execute(
                """
                INSERT INTO ingestion_metadata (
                    source_file,
                    target_table,
                    sha256,
                    size_bytes,
                    row_count,
                    column_count,
                    ingested_at,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    metadata["source_file"],
                    target_table,
                    metadata["sha256"],
                    metadata["size_bytes"],
                    metadata["row_count"],
                    metadata["column_count"],
                    ingested_at,
                    "SUCCESS",
                ),
            )

            connection.commit()

            return {
                **metadata,
                "target_table": target_table,
                "ingested_at": ingested_at,
                "status": "SUCCESS",
            }

        except Exception:
            connection.rollback()
            raise


def run_ingestion(
    db_path: Path = RAW_DB,
    master_path: Path = MASTER_CSV,
    fighter_path: Path = FIGHTER_CSV,
) -> list[dict[str, str | int]]:
    """Orquesta la ingesta de las fuentes de Fight Intelligence."""

    datasets = (
        (master_path, "raw_master"),
        (fighter_path, "raw_fighter"),
    )

    results = []

    for file_path, target_table in datasets:
        result = ingest_dataset(
            db_path,
            file_path,
            target_table,
        )

        results.append(result)

    return results
