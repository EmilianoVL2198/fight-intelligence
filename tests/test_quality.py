"""Pruebas unitarias del modulo de calidad de datos."""

import pandas as pd
import pytest

from Utilidades.quality import (
    calculate_completeness,
    calculate_sha256,
    count_duplicates,
    detect_all_zero_rows,
    detect_same_fighter,
    get_dimensions,
    get_missing_values,
    validate_columns,
    validate_dimensions,
    validate_foreign_key,
    validate_natural_key,
    validate_result_consistency,
    validate_winner_consistency,
)


def test_get_dimensions():
    """Comprueba las dimensiones de un DataFrame."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "name": ["A", "B", "C"],
        }
    )

    assert get_dimensions(df) == {
        "rows": 3,
        "columns": 2,
    }


def test_get_dimensions_empty():
    """Comprueba las dimensiones de un DataFrame vacio."""
    df = pd.DataFrame()

    assert get_dimensions(df) == {
        "rows": 0,
        "columns": 0,
    }


def test_validate_dimensions_correct():
    """Acepta dimensiones correctas."""
    df = pd.DataFrame({"id": [1, 2, 3]})

    assert validate_dimensions(df, 3, 1) is True


def test_validate_dimensions_incorrect():
    """Rechaza dimensiones incorrectas."""
    df = pd.DataFrame({"id": [1, 2, 3]})

    assert validate_dimensions(df, 5, 2) is False


def test_validate_columns_present():
    """Comprueba que existan las columnas requeridas."""
    df = pd.DataFrame(
        {
            "id": [1],
            "name": ["A"],
        }
    )

    assert validate_columns(df, ["id", "name"]) == []


def test_validate_columns_missing():
    """Detecta columnas inexistentes."""
    df = pd.DataFrame({"id": [1]})

    assert validate_columns(df, ["id", "name", "age"]) == ["name", "age"]


def test_validate_natural_key_valid():
    """Acepta identificadores unicos y presentes."""
    df = pd.DataFrame(
        {
            "id": ["F001", "F002", "F003"],
        }
    )

    result = validate_natural_key(df, "id")

    assert result["is_valid"] is True
    assert result["null_values"] == 0
    assert result["blank_values"] == 0
    assert result["duplicate_values"] == 0
    assert result["unique_values"] == 3


def test_validate_natural_key_invalid():
    """Detecta identificadores nulos, vacios y duplicados."""
    df = pd.DataFrame(
        {
            "id": ["F001", "F002", "F001", None, "   "],
        }
    )

    result = validate_natural_key(df, "id")

    assert result["is_valid"] is False
    assert result["null_values"] == 1
    assert result["blank_values"] == 1
    assert result["duplicate_values"] == 1
    assert result["unique_values"] == 2


def test_validate_natural_key_missing_column():
    """Comprueba el manejo de columnas inexistentes."""
    df = pd.DataFrame({"id": [1, 2, 3]})

    with pytest.raises(ValueError):
        validate_natural_key(df, "unknown")


def test_count_duplicates():
    """Detecta filas completamente duplicadas."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 1],
            "name": ["A", "B", "A"],
        }
    )

    assert count_duplicates(df) == 1


def test_count_duplicates_without_duplicates():
    """Comprueba un DataFrame sin filas duplicadas."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "name": ["A", "B", "C"],
        }
    )

    assert count_duplicates(df) == 0


def test_get_missing_values():
    """Detecta valores nulos y cadenas vacias."""
    df = pd.DataFrame(
        {
            "name": ["A", None, "   ", "D"],
            "age": [20, 25, None, 30],
        }
    )

    report = get_missing_values(df)

    assert report.loc["name", "null_values"] == 1
    assert report.loc["name", "blank_values"] == 1
    assert report.loc["name", "missing_values"] == 2
    assert report.loc["name", "missing_percentage"] == 50.0

    assert report.loc["age", "missing_values"] == 1
    assert report.loc["age", "missing_percentage"] == 25.0


def test_get_missing_values_without_missing():
    """Comprueba un DataFrame sin valores faltantes."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "name": ["A", "B", "C"],
        }
    )

    report = get_missing_values(df)

    assert report["missing_values"].sum() == 0
    assert (report["completeness_percentage"] == 100).all()


def test_get_missing_values_zero_is_valid():
    """Comprueba que los ceros no se consideren faltantes."""
    df = pd.DataFrame(
        {
            "statistics": [0, 0, 5, 10],
        }
    )

    report = get_missing_values(df)

    assert report.loc["statistics", "missing_values"] == 0
    assert report.loc["statistics", "completeness_percentage"] == 100


def test_calculate_completeness():
    """Comprueba el porcentaje general de completitud."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "name": ["A", None, "   ", "D"],
        }
    )

    result = calculate_completeness(df)

    assert result["total_cells"] == 8
    assert result["missing_cells"] == 2
    assert result["present_cells"] == 6
    assert result["completeness_percentage"] == 75.0


def test_calculate_completeness_full():
    """Comprueba un DataFrame completamente lleno."""
    df = pd.DataFrame(
        {
            "id": [1, 2],
            "name": ["A", "B"],
        }
    )

    result = calculate_completeness(df)

    assert result["total_cells"] == 4
    assert result["missing_cells"] == 0
    assert result["present_cells"] == 4
    assert result["completeness_percentage"] == 100.0


def test_calculate_completeness_empty():
    """Comprueba el manejo de un DataFrame vacio."""
    df = pd.DataFrame()

    with pytest.raises(ValueError):
        calculate_completeness(df)


def test_detect_all_zero_rows():
    """Detecta filas con todas las estadisticas en cero."""
    df = pd.DataFrame(
        {
            "strikes": [10, 0, 0, 5],
            "takedowns": [2, 0, 3, 0],
        }
    )

    result = detect_all_zero_rows(df, ["strikes", "takedowns"])

    assert result.tolist() == [False, True, False, False]


def test_detect_all_zero_rows_with_null():
    """Comprueba que un valor nulo no equivale a cero."""
    df = pd.DataFrame(
        {
            "strikes": [0, 0, None],
            "takedowns": [0, None, 0],
        }
    )

    result = detect_all_zero_rows(df, ["strikes", "takedowns"])

    assert result.tolist() == [True, False, False]


def test_detect_all_zero_rows_missing_column():
    """Comprueba el manejo de columnas inexistentes."""
    df = pd.DataFrame(
        {
            "strikes": [0, 10],
        }
    )

    with pytest.raises(ValueError):
        detect_all_zero_rows(df, ["strikes", "unknown"])


def test_detect_all_zero_rows_empty_columns():
    """Rechaza una lista vacia de columnas."""
    df = pd.DataFrame(
        {
            "strikes": [0, 10],
        }
    )

    with pytest.raises(ValueError):
        detect_all_zero_rows(df, [])


def test_detect_all_zero_rows_non_numeric():
    """Rechaza columnas que no son numericas."""
    df = pd.DataFrame(
        {
            "strikes": ["0", "10"],
        }
    )

    with pytest.raises(ValueError):
        detect_all_zero_rows(df, ["strikes"])


def test_calculate_sha256_known_hash(tmp_path):
    """Comprueba el resultado contra un hash conocido."""
    file = tmp_path / "example.txt"
    file.write_bytes(b"abc")

    expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

    assert calculate_sha256(file) == expected


def test_calculate_sha256_length(tmp_path):
    """Comprueba la longitud y formato hexadecimal."""
    file = tmp_path / "example.txt"
    file.write_bytes(b"Fight Intelligence")

    result = calculate_sha256(file)

    assert len(result) == 64
    assert all(char in "0123456789abcdef" for char in result)


def test_calculate_sha256_identical_files(tmp_path):
    """Comprueba que archivos identicos tengan el mismo hash."""
    original = tmp_path / "original.txt"
    copy = tmp_path / "copy.txt"

    original.write_bytes(b"Fight Intelligence")
    copy.write_bytes(b"Fight Intelligence")

    assert calculate_sha256(original) == calculate_sha256(copy)


def test_calculate_sha256_different_files(tmp_path):
    """Comprueba que archivos diferentes tengan hashes distintos."""
    original = tmp_path / "original.txt"
    modified = tmp_path / "modified.txt"

    original.write_bytes(b"Fight Intelligence")
    modified.write_bytes(b"Fight Intelligence!")

    assert calculate_sha256(original) != calculate_sha256(modified)


def test_calculate_sha256_empty_file(tmp_path):
    """Comprueba el hash de un archivo vacio."""
    file = tmp_path / "empty.txt"
    file.write_bytes(b"")

    expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    assert calculate_sha256(file) == expected


def test_calculate_sha256_large_file(tmp_path):
    """Comprueba la lectura de archivos en multiples bloques."""
    import hashlib

    file = tmp_path / "large.txt"
    content = b"Fight Intelligence" * 2000

    file.write_bytes(content)

    expected = hashlib.sha256(content).hexdigest()

    assert calculate_sha256(file) == expected


def test_calculate_sha256_missing_file(tmp_path):
    """Comprueba el manejo de archivos inexistentes."""
    file = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError):
        calculate_sha256(file)


def test_validate_foreign_key_valid():
    """Acepta referencias existentes en el catalogo."""
    df = pd.DataFrame(
        {
            "fighter": ["F001", "F002", "F001"],
        }
    )

    reference = pd.DataFrame(
        {
            "id": ["F001", "F002"],
        }
    )

    result = validate_foreign_key(df, "fighter", reference, "id")

    assert result["is_valid"] is True
    assert result["total_references"] == 3
    assert result["valid_references"] == 3
    assert result["orphan_references"] == 0
    assert result["null_references"] == 0
    assert result["blank_references"] == 0


def test_validate_foreign_key_orphan():
    """Detecta referencias inexistentes."""
    df = pd.DataFrame(
        {
            "fighter": ["F001", "F999"],
        }
    )

    reference = pd.DataFrame(
        {
            "id": ["F001", "F002"],
        }
    )

    result = validate_foreign_key(df, "fighter", reference, "id")

    assert result["is_valid"] is False
    assert result["valid_references"] == 1
    assert result["orphan_references"] == 1


def test_validate_foreign_key_null_not_allowed():
    """Rechaza referencias nulas cuando no se permiten."""
    df = pd.DataFrame(
        {
            "fighter": ["F001", None],
        }
    )

    reference = pd.DataFrame({"id": ["F001"]})

    result = validate_foreign_key(df, "fighter", reference, "id")

    assert result["is_valid"] is False
    assert result["null_references"] == 1


def test_validate_foreign_key_null_allowed():
    """Acepta referencias nulas cuando se permiten."""
    df = pd.DataFrame(
        {
            "fighter": ["F001", None],
        }
    )

    reference = pd.DataFrame({"id": ["F001"]})

    result = validate_foreign_key(
        df,
        "fighter",
        reference,
        "id",
        allow_null=True,
    )

    assert result["is_valid"] is True
    assert result["null_references"] == 1
    assert result["valid_references"] == 1


def test_validate_foreign_key_blank():
    """Rechaza cadenas vacias incluso si permite nulos."""
    df = pd.DataFrame(
        {
            "fighter": ["F001", "   "],
        }
    )

    reference = pd.DataFrame({"id": ["F001"]})

    result = validate_foreign_key(
        df,
        "fighter",
        reference,
        "id",
        allow_null=True,
    )

    assert result["is_valid"] is False
    assert result["blank_references"] == 1


def test_validate_foreign_key_missing_column():
    """Comprueba una columna de origen inexistente."""
    df = pd.DataFrame({"fighter": ["F001"]})
    reference = pd.DataFrame({"id": ["F001"]})

    with pytest.raises(ValueError):
        validate_foreign_key(df, "unknown", reference, "id")


def test_validate_foreign_key_missing_reference_column():
    """Comprueba una columna de referencia inexistente."""
    df = pd.DataFrame({"fighter": ["F001"]})
    reference = pd.DataFrame({"id": ["F001"]})

    with pytest.raises(ValueError):
        validate_foreign_key(df, "fighter", reference, "unknown")


def test_validate_winner_consistency_valid():
    """Acepta ganadores que participaron en el combate."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001", "F001"],
            "b_fighter_id": ["F002", "F002"],
            "winner_id": ["F001", "F002"],
        }
    )

    result = validate_winner_consistency(df)

    assert result.tolist() == [False, False]


def test_validate_winner_consistency_invalid():
    """Detecta ganadores ajenos al combate."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001"],
            "b_fighter_id": ["F002"],
            "winner_id": ["F999"],
        }
    )

    result = validate_winner_consistency(df)

    assert result.tolist() == [True]


def test_validate_winner_consistency_missing_winner():
    """Excluye ganadores nulos y vacios de esta regla."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001", "F001"],
            "b_fighter_id": ["F002", "F002"],
            "winner_id": [None, "   "],
        }
    )

    result = validate_winner_consistency(df)

    assert result.tolist() == [False, False]


def test_validate_winner_consistency_missing_column():
    """Comprueba el manejo de columnas inexistentes."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001"],
            "winner_id": ["F001"],
        }
    )

    with pytest.raises(ValueError):
        validate_winner_consistency(df)


def test_detect_same_fighter_valid():
    """Acepta participantes diferentes."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001", "F002"],
            "b_fighter_id": ["F002", "F003"],
        }
    )

    result = detect_same_fighter(df)

    assert result.tolist() == [False, False]


def test_detect_same_fighter_invalid():
    """Detecta el mismo peleador en ambas esquinas."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001", "F002"],
            "b_fighter_id": ["F001", "F003"],
        }
    )

    result = detect_same_fighter(df)

    assert result.tolist() == [True, False]


def test_detect_same_fighter_missing_values():
    """Evita confundir identificadores ausentes."""
    df = pd.DataFrame(
        {
            "r_fighter_id": [None, "   ", "F001"],
            "b_fighter_id": [None, "   ", None],
        }
    )

    result = detect_same_fighter(df)

    assert result.tolist() == [False, False, False]


def test_detect_same_fighter_missing_column():
    """Comprueba el manejo de columnas inexistentes."""
    df = pd.DataFrame(
        {
            "r_fighter_id": ["F001"],
        }
    )

    with pytest.raises(ValueError):
        detect_same_fighter(df)


@pytest.mark.parametrize(
    "status, winner, expected",
    [
        ("win", "F001", False),
        ("win", None, True),
        ("draw", None, False),
        ("draw", "F002", True),
        ("no_contest", None, False),
        ("no_contest", "F003", True),
        ("unknown", None, True),
        (None, None, True),
        ("draw", "   ", True),
        ("win", "   ", True),
    ],
)
def test_validate_result_consistency(status, winner, expected):
    """Comprueba diferentes reglas de negocio."""
    df = pd.DataFrame(
        {
            "result_status": [status],
            "winner_id": [winner],
        }
    )

    result = validate_result_consistency(df)

    assert result.tolist() == [expected]
