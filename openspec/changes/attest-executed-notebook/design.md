# Design

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Decisión

El ejecutor publica en el espacio de nombres la ruta del notebook que ejecuta, y la celda del
resumen la usa con la ruta del repositorio como respaldo.

## Alternativas consideradas

### 1. El ejecutor inyecta la ruta ejecutada · **elegida**

`run_notebook` ya conoce `notebook_path`; basta con dejarla en el espacio de nombres que
comparte con las celdas. La celda hace:

```python
notebook_path = Path(globals().get("__notebook_path__", ROOT / "notebooks/01_eda.ipynb"))
```

A favor: contrato explícito y de una sola dirección, legible desde la propia celda; el
ejecutor sigue siendo un lanzador tonto, sin opinión sobre el informe; conserva la ejecución
manual en Jupyter, que `docs/eda.md` documenta.

En contra: añade una variable convenida entre ejecutor y notebook, que hay que documentar
para que nadie la renombre a la ligera.

### 2. El ejecutor inyecta la huella ya calculada

Más fuerte: el ejecutor parsea el notebook de todas formas, así que podría publicar el digest
de las celdas que compiló. Haría **imposible** atestiguar un fichero que no se ejecutó, y
eliminaría la doble lectura del `.ipynb`.

Descartada por ahora: traslada una decisión de procedencia del informe al ejecutor, que hoy
no sabe nada del informe —  «no es un sandbox», solo ejecuta celdas confiables—, y obliga a
que el notebook dependa del ejecutor incluso para la ejecución manual. Resuelve el mismo
defecto con más alcance; si el contrato de la variable resultara frágil, es la salida natural.

### 3. Derivar la ruta del frame

Las celdas se compilan con `f"{notebook_path}:cell-{index}"` como nombre de fichero, así que
`inspect.currentframe().f_code.co_filename` la contiene. No tocaría `src/` y por tanto no
necesitaría esta propuesta.

Descartada: depende de un formato no documentado del propio ejecutor, que nadie se ha
comprometido a mantener, y habría que partir la cadena por `:` —  frágil en Windows, donde la
ruta ya lleva `:` en la letra de unidad. Evitar una propuesta no es razón para elegir la peor
ingeniería.

### 4. Dejar de publicar la huella del notebook

Si no puede sostenerse, se retira. Descartada: `training-eda` exige registrar las huellas de
notebook, CSV, manifiesto, lockfile y figuras, y el informe de #45 se apoya en esa
trazabilidad para la evaluación. El problema es que la huella apunta mal, no que sobre.

## Verification

- Ejecutar un notebook copiado en otra ruta, con una celda modificada, y comprobar que el
  informe declara **su** huella y no la del repositorio. Con el código actual esa prueba pasa
  en falso, así que debe escribirse primero y verse fallar.
- Ejecutar el notebook del repositorio y comprobar que la huella no cambia respecto a la
  publicada: el arreglo no debe alterar los artefactos de un árbol correcto.
- Comprobar que la celda sigue funcionando sin la variable inyectada, que es el caso de
  Jupyter.

## Límites

No cubre `executor_source_sha256` ni `uv_lock_sha256`, que ya se corrigieron en #85, ni
convierte el ejecutor en un entorno aislado. Una celda que reescriba la variable inyectada
puede seguir mintiendo: esto cierra un error, no un ataque.
