"""Fachada académica de las utilidades de calidad existentes."""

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

__all__ = [
    "calculate_completeness",
    "calculate_sha256",
    "count_duplicates",
    "detect_all_zero_rows",
    "detect_same_fighter",
    "get_dimensions",
    "get_missing_values",
    "validate_columns",
    "validate_dimensions",
    "validate_foreign_key",
    "validate_natural_key",
    "validate_result_consistency",
    "validate_winner_consistency",
]
