# Tasks

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## 1. Prueba en rojo

- [x] 1.1 Copiar el notebook a otra ruta con una celda modificada, ejecutarlo con
  `run_notebook` y exigir que `notebook_source_sha256` sea el de esa copia. Comprobar que
  falla con el código actual, declarando la huella del notebook del repositorio.
- [x] 1.2 Añadir el caso de respaldo: ejecutar la celda sin la variable inyectada y exigir que
  siga calculando la huella de la ruta del repositorio, que es el camino de Jupyter.

## 2. Ejecutor

- [x] 2.1 Publicar en el espacio de nombres la ruta resuelta del notebook que se ejecuta, antes
  de la primera celda, y documentarla en el docstring de `run_notebook` como contrato con el
  notebook.
- [x] 2.2 Comprobar que no cambia nada más del espacio de nombres compartido y que las pruebas
  existentes del ejecutor siguen pasando.

## 3. Notebook

- [x] 3.1 Leer el notebook a hashear desde esa variable, con la ruta del repositorio como
  respaldo, sin cambiar el resto del resumen.
- [x] 3.2 Regenerar `reports/` y comprobar que `notebook_source_sha256` solo cambia por la
  edición de la celda, y que las demás huellas y los cuatro SVG no cambian.

## 4. Documentación y cierre

- [x] 4.1 Anotar en `docs/eda.md` qué acredita la huella y de dónde sale la ruta, para que el
  siguiente que la lea no vuelva a fijarla.
- [x] 4.2 `task check` en verde y verificación en Windows nativo.
