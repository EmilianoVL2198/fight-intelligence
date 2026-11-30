# Dashboard — bloque 2

Ejecutar desde la raíz: `python -m streamlit run streamlit/app.py`.
DEMO es explícito y predeterminado; SERVING usa la ruta oficial y el proveedor de solo lectura del bloque 1. No hay fallback silencioso. Las otras cinco páginas son marcadores de navegación.

Overview distingue totales globales de vw_data_quality y conteos filtrados de vw_fight_overview. Los filtros son inclusivos por fecha y categoría original; una selección vacía devuelve cero filas. No se recalculan tasas deportivas. Métodos de victoria solo incluyen result_status win; nulos se muestran N/D. El gráfico de categorías muestra las 15 más frecuentes. No se modifican dependencias ni contratos. No abrir Streamlit durante publicación de SERVING.

Pruebas: `python -m pytest tests/test_dashboard_filters.py tests/test_dashboard_app.py -v`. La validación de AppTest, Ruff y SERVING debe realizarse en el entorno oficial.
