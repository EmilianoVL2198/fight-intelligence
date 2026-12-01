
# Guía de colaboración

## Fight Intelligence

Este documento establece las convenciones de desarrollo
colaborativo del proyecto.

## Estrategia de ramas

- `main`: versiones estables y verificadas.
- `develop`: integración y pruebas.
- `feature/*`: desarrollo de funcionalidades.
- `fix/*`: corrección de errores.
- `docs/*`: documentación.

No se realizarán cambios directamente sobre main durante
el desarrollo.

## Flujo de trabajo

1. Actualizar la rama develop.
2. Crear una rama para la tarea asignada.
3. Implementar y verificar los cambios.
4. Realizar commits descriptivos.
5. Publicar la rama en GitHub.
6. Crear un Pull Request hacia develop.
7. Solicitar la revisión del otro colaborador.
8. Integrar los cambios después de su aprobación.

## Convenciones de commits

| Prefijo | Propósito |
|---|---|
| feat | Nueva funcionalidad |
| fix | Corrección de errores |
| docs | Documentación |
| chore | Configuración |
| refactor | Reestructuración |
| test | Pruebas |
| perf | Optimización |

## Estándares de código

- Utilizar nombres descriptivos en inglés.
- Incorporar Type Hints en las funciones.
- Documentar funciones mediante docstrings.
- Centralizar las rutas en Utilidades/config.py.
- Verificar la calidad del código mediante Ruff.
- Implementar pruebas mediante Pytest.
- Evitar rutas absolutas y credenciales en el código.

## Gestión de datos

- Preservar los archivos originales sin modificaciones.
- Documentar las fuentes y sus licencias.
- Garantizar la trazabilidad de las transformaciones.
- No publicar credenciales ni entornos virtuales.
- Mantener reproducibles los productos del pipeline.
- Diferenciar valores nulos de valores iguales a cero.

## Criterios de aceptación

Una funcionalidad se considera terminada cuando:

- Cumple con su objetivo.
- Se ejecuta correctamente.
- Supera las validaciones correspondientes.
- Cuenta con documentación suficiente.
- Ha sido revisada por el otro colaborador.
