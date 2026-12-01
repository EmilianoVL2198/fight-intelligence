# Dashboard — bloque 1

Contrato SERVING v1.1, secciones 5–7. Las siete vistas se consumen por nombre
permitido y se comprueba su granularidad y tipos. DEMO contiene tres combates
ficticios, no datos reales. Las tasas resumen son fixtures explícitos, no
fórmulas de negocio. No se incluye todavía interfaz Streamlit ni filtros.

SERVING abre DuckDB read_only en un subproceso por lectura y devuelve Arrow
IPC; así SIGILL no termina el proceso de interfaz. No hay fallback automático.
No ejecutar durante publicación de SERVING. La validación de tipos SQL y la
compatibilidad Arrow requieren prueba con DuckDB 2.0.1 real. Los tipos pandas
son nullable. No se modifican dependencias ni archivos de otras capas.

Desde la raíz: `python -m pytest tests/test_dashboard_contract.py
 tests/test_dashboard_demo.py tests/test_dashboard_provider.py -v`.
Ejecutar Ruff sobre los archivos nuevos. Los filtros y navegación se añaden
posteriormente. Las tasas con filtros arbitrarios requieren acuerdo con Emi.
