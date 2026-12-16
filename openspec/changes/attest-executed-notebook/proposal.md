# Proposal

## Why

`notebook_source_sha256` pretende acreditar con qué código se generaron los agregados
publicados, pero la celda que lo calcula lee una ruta fija del repositorio en lugar del
notebook que se está ejecutando. `run_notebook(Path("otro.ipynb"))` escribe un informe que
declara la huella del notebook intacto mientras los números vienen de otro fichero, y
`test_published_report_matches_current_sources` pasa igualmente.

Una huella que puede señalar a un fichero distinto del ejecutado no acredita nada: es la
garantía de procedencia del informe, y hoy no se sostiene. Detectado en la revisión de la
PR #80 (#86).

## What Changes

- El ejecutor compartido SHALL comunicar a las celdas qué notebook está ejecutando, de forma
  explícita y en una sola dirección: hoy tiene esa ruta y no la publica.
- La celda que construye el resumen SHALL calcular `notebook_source_sha256` sobre ese
  notebook, con la ruta del repositorio solo como respaldo para ejecución manual en Jupyter.
- Las pruebas SHALL cubrir el caso que hoy pasa en falso: ejecutar un notebook en otra ruta y
  comprobar que el informe declara su huella, no la del repositorio.

No cambia qué campos publica el informe, ni los valores sobre un árbol correcto: ejecutando
el notebook del repositorio, la huella es la misma de ahora. No convierte el ejecutor en un
sandbox ni interpreta magias de IPython; sigue recibiendo solo código confiable.

## Capabilities

### Modified Capabilities

- `training-eda`: la huella del notebook pasa a acreditar el notebook ejecutado, no una ruta
  fija, de modo que el control de procedencia no pueda atribuirse una fuente que no corrió.
