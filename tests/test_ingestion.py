"""Pruebas automatizadas de la capa RAW."""

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from Utilidades import ingestion


@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    """Genera un CSV temporal para las pruebas."""

    file_path = tmp_path / "sample.csv"

    file_path.write_text(
        "fighter_id,fighter_name,weight\n"
        "001,Fighter A,170.00\n"
        "002,Fighter B,\n"
        "003,NA,0\n",
        encoding="utf-8",
    )

    return file_path


@pytest.fixture
def test_db(tmp_path: Path) -> Path:
    """Proporciona una ruta temporal para SQLite."""

    return tmp_path / "test_raw.db"


def test_calculate_sha256(sample_csv: Path) -> None:
    """Comprueba el cálculo de la huella digital."""

    expected = hashlib.sha256(sample_csv.read_bytes()).hexdigest()

    assert ingestion.calculate_sha256(sample_csv) == expected


def test_read_raw_csv(sample_csv: Path) -> None:
    """Comprueba la preservación de valores originales."""

    df = ingestion.read_raw_csv(sample_csv)

    assert df.shape == (3, 3)

    assert df.iloc[0]["fighter_id"] == "001"
    assert df.iloc[0]["weight"] == "170.00"
    assert df.iloc[1]["weight"] == ""
    assert df.iloc[2]["fighter_name"] == "NA"
    assert df.iloc[2]["weight"] == "0"


def test_missing_file(tmp_path: Path) -> None:
    """Comprueba el manejo de archivos inexistentes."""

    with pytest.raises(FileNotFoundError):
        ingestion.read_raw_csv(tmp_path / "missing.csv")


def test_first_ingestion(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Comprueba la primera carga de un dataset."""

    result = ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    assert result["status"] == "SUCCESS"
    assert result["row_count"] == 3

    with closing(sqlite3.connect(test_db)) as conn:
        count = conn.execute("SELECT COUNT(*) FROM raw_fighter").fetchone()[0]

        metadata_count = conn.execute(
            "SELECT COUNT(*) FROM ingestion_metadata"
        ).fetchone()[0]

        assert count == 3
        assert metadata_count == 1


def test_idempotency(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Comprueba que repetir la ingesta no duplica datos."""

    first = ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    second = ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    assert first["status"] == "SUCCESS"
    assert second["status"] == "SKIPPED"

    with closing(sqlite3.connect(test_db)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM raw_fighter").fetchone()[0] == 3

        assert (
            conn.execute("SELECT COUNT(*) FROM ingestion_metadata").fetchone()[0] == 1
        )


def test_updated_source(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Comprueba la ingesta de una versión actualizada."""

    first = ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    with sample_csv.open("a", encoding="utf-8") as file:
        file.write("004,Fighter D,185\n")

    second = ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    assert second["status"] == "SUCCESS"
    assert second["row_count"] == 4
    assert first["sha256"] != second["sha256"]

    with closing(sqlite3.connect(test_db)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM raw_fighter").fetchone()[0] == 4

        assert (
            conn.execute("SELECT COUNT(*) FROM ingestion_metadata").fetchone()[0] == 2
        )


def test_restore_previous_version(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Comprueba la restauración de una versión anterior."""

    original = sample_csv.read_bytes()

    first = ingestion.ingest_dataset(test_db, sample_csv, "raw_fighter")

    with sample_csv.open("a", encoding="utf-8") as file:
        file.write("004,Fighter D,185\n")

    second = ingestion.ingest_dataset(test_db, sample_csv, "raw_fighter")

    sample_csv.write_bytes(original)

    third = ingestion.ingest_dataset(test_db, sample_csv, "raw_fighter")

    assert second["sha256"] != first["sha256"]
    assert third["status"] == "SUCCESS"
    assert third["sha256"] == first["sha256"]
    assert third["row_count"] == 3

    with closing(sqlite3.connect(test_db)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM raw_fighter").fetchone()[0] == 3

        assert (
            conn.execute("SELECT COUNT(*) FROM ingestion_metadata").fetchone()[0] == 3
        )


def test_rollback(
    sample_csv: Path,
    test_db: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Comprueba la atomicidad ante un fallo de ingesta."""

    ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    with closing(sqlite3.connect(test_db)) as conn:
        original_rows = conn.execute(
            "SELECT * FROM raw_fighter ORDER BY rowid"
        ).fetchall()

        original_metadata = conn.execute("SELECT * FROM ingestion_metadata").fetchall()

    with sample_csv.open("a", encoding="utf-8") as file:
        file.write("004,Fighter D,185\n")

    def forced_error(*args, **kwargs) -> None:
        raise RuntimeError("Fallo simulado de validación")

    monkeypatch.setattr(
        ingestion,
        "validate_ingestion",
        forced_error,
    )

    with pytest.raises(
        RuntimeError,
        match="Fallo simulado",
    ):
        ingestion.ingest_dataset(
            test_db,
            sample_csv,
            "raw_fighter",
        )

    with closing(sqlite3.connect(test_db)) as conn:
        current_rows = conn.execute(
            "SELECT * FROM raw_fighter ORDER BY rowid"
        ).fetchall()

        current_metadata = conn.execute("SELECT * FROM ingestion_metadata").fetchall()

        assert current_rows == original_rows
        assert current_metadata == original_metadata


def test_invalid_target(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Rechaza tablas que no pertenecen a la capa RAW."""

    with pytest.raises(ValueError):
        ingestion.ingest_dataset(
            test_db,
            sample_csv,
            "unauthorized_table",
        )


def test_modified_raw_content(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Detecta modificaciones externas en los datos RAW."""

    ingestion.ingest_dataset(
        test_db,
        sample_csv,
        "raw_fighter",
    )

    with closing(sqlite3.connect(test_db)) as conn, conn:
        conn.execute(
            """
                UPDATE raw_fighter
                SET fighter_name = 'Modified'
                WHERE fighter_id = '001'
                """
        )

    with pytest.raises(
        ValueError,
        match="Contenido diferente",
    ):
        ingestion.ingest_dataset(
            test_db,
            sample_csv,
            "raw_fighter",
        )


def test_run_ingestion(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Comprueba la orquestación de ambas fuentes."""

    results = ingestion.run_ingestion(
        db_path=test_db,
        master_path=sample_csv,
        fighter_path=sample_csv,
    )

    assert len(results) == 2

    assert results[0]["target_table"] == "raw_master"
    assert results[1]["target_table"] == "raw_fighter"

    assert all(result["status"] == "SUCCESS" for result in results)


def test_run_ingestion_idempotency(
    sample_csv: Path,
    test_db: Path,
) -> None:
    """Comprueba la idempotencia del pipeline completo."""

    ingestion.run_ingestion(
        test_db,
        sample_csv,
        sample_csv,
    )

    results = ingestion.run_ingestion(
        test_db,
        sample_csv,
        sample_csv,
    )

    assert all(result["status"] == "SKIPPED" for result in results)

    with closing(sqlite3.connect(test_db)) as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM ingestion_metadata").fetchone()[0] == 2
        )


@pytest.mark.parametrize(
    "content",
    [
        "id,id\n001,002\n",
        "id,\n001,002\n",
        "id,name\n001\n",
        "id,name\n001,Fighter A,170\n",
        "",
    ],
    ids=[
        "duplicate_headers",
        "empty_header",
        "missing_fields",
        "extra_fields",
        "empty_file",
    ],
)
def test_invalid_csv_structure(
    tmp_path: Path,
    content: str,
) -> None:
    """Rechaza archivos CSV estructuralmente incorrectos."""

    file_path = tmp_path / "invalid.csv"

    file_path.write_text(
        content,
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        ingestion.read_raw_csv(file_path)
