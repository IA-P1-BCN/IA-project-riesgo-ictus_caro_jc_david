# EDA corto · historia #8, tareas #9 y #10

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Sin uso de AGY en esta implementación.

## Alcance y fuentes

- Cálculos, gráficos y propuestas: [01_eda.ipynb](../notebooks/01_eda.ipynb).
- Ejecución: [src/eda.py](../src/eda.py), única función que usan comando y pruebas.
  Ejecuta Python confiable del proyecto; no es un sandbox ni un motor completo de Jupyter.
- Resultados registrados: [reports/eda_summary.json](../reports/eda_summary.json).
  Son agregados de entrenamiento, no filas individuales ni métricas de un modelo.
- Gráficos: `reports/figures/eda_*.svg`, enlazados desde el notebook. No contienen puntos
  de pacientes individuales. Se conserva el notebook sin salidas para no duplicar resultados.
- Datos: CSV aprobado por el equipo, verificado por `task data:fetch`; no se publica.
- Pertenencias: manifiesto existente de #14, sin recalcular la división dentro del EDA.
  Ver [partición](particion.md). #64 está integrada en `main` mediante `4e6252f`;
  esta rama incorpora esa revisión, incluido el manifiesto compartido, sin regenerarlo.

## Resultados observados (entrenamiento; cifras conservadas tras la revisión del 11/12/2026)

| Comprobación | Resultado |
|---|---|
| Pacientes analizados | 3066; 149 con ictus registrado (4,86 %) |
| Ausentes de `bmi` | 139 (4,53 %); otras columnas sin nulos en entrenamiento |
| Ausencia de `bmi` por resultado real | 30/149 con ictus (20,13 %); 109/2917 sin ictus registrado (3,74 %) |
| Tabaquismo `Unknown` | 932 pacientes; desconocido no equivale a nunca fumador |
| Duplicados | 0 completos y 0 al excluir `id` en entrenamiento |
| `gender=Other` | 1 paciente; se omite todo el desglose de ictus por género, sin eliminar registros |
| `work_type` | `children`: 421; `Never_worked`: 7, categorías distintas |

La tabla es una instantánea del resultado identificado por las huellas del JSON. Si el
notebook cambia, regenerar los artefactos y revisar esta evidencia; las cifras no son
configuración. El JSON registra huellas del CSV, manifiesto, fuentes del notebook,
ejecutor Python, lockfile y SVG, y versiones de las bibliotecas.

La correlación de Pearson compara cada variable continua con el resultado real `stroke`
en los casos completos de entrenamiento: edad **0,2425** (3066 pacientes), glucosa media
**0,1373** (3066) e IMC **0,0475** (2927). No es importancia de un modelo, precisión,
porcentaje de varianza ni evidencia causal. Una correlación pequeña no descarta utilidad.

Se observa ictus registrado en 37/294 pacientes con hipertensión (12,59 %), frente a
112/2772 sin hipertensión (4,04 %); y en 27/168 con cardiopatía (16,07 %), frente a
122/2898 sin ella (4,21 %). No son comparaciones ajustadas por edad u otros factores.

Si una variable contiene alguna categoría con menos de 30 pacientes, se omiten los
recuentos de ictus y las tasas de **todas** sus
categorías: ocultar solo la pequeña permitiría reconstruir su resultado por resta.
Los pacientes siguen en entrenamiento; únicamente cambia el detalle publicado.
Es una reducción de exposición, no una garantía general de anonimato ni fiabilidad estadística.
También hay grupos grandes con pocos positivos.
`work_age` publica solo categoría laboral, número de pacientes y mediana de edad; la mediana
es `null` bajo el límite de 30. Se retiran `minimum` y `maximum` del JSON y del texto.
No se publican edades extremas ni se infiere una regla universal de asignación laboral.
Estos cambios no eliminan versiones anteriores ya publicadas en el historial o sus copias.

### Criterio de publicación propuesto y coste

El límite de 30 implementado en esta entrega es una propuesta para revisión del equipo,
registrada en [acuerdos](agents/acuerdos.md), no un acuerdo unánime ni un umbral de anonimato
validado. Se conserva la propuesta sin agrupar categorías; la aprobación de la PR no se
presenta como una prueba estadística de privacidad.

En la reserva actual, pasar de 5 a 30 añade la supresión del desglose de `work_type`, debido
a `Never_worked` (7 pacientes); `gender` ya estaba suprimida por una categoría de un paciente.
Por tanto, ya no se publican recuentos de ictus ni tasas para **ninguna** categoría laboral,
incluidas `Govt_job`, `Private`, `Self-employed` y `children`, aunque tengan grupos grandes.
Se pierde ese contraste descriptivo entre categorías; los tamaños de grupo se mantienen.
La supresión completa evita reconstruir el resultado omitido restando los otros grupos del
total. Se conservan las asociaciones numéricas y las demás variables que cumplen el límite.

No se une `Never_worked` con `children`: son etiquetas distintas y su proximidad de edades
no prueba equivalencia. Agruparlas sería otra decisión del contrato #12, no una corrección
silenciosa de este informe. No se modifican el CSV, los pacientes ni la codificación futura.
H-IMC-01 continúa como hipótesis pendiente de contraste, no como mejora demostrada.

## Propuestas de preparación (#10, todavía no implementadas)

1. Excluir `id` de los predictores por ser identificador; mantener trazabilidad local.
2. No descartar pacientes por `bmi` ausente. Conservar la mediana de entrenamiento como
   referencia y contrastar la **hipótesis H-IMC-01** descrita abajo, manteniendo el indicador
   de ausencia original. No asumir que los valores falten al azar ni implementar todavía
   una regla de imputación distinta.
3. Conservar `Other` y su registro, sin inferir su significado clínico.
4. Conservar `Unknown` y separar `children` de `Never_worked`; no inventar equivalencias.
5. Formalizar codificación, nulos y categorías nuevas en #12. No se implementan #12 ni #13
   dentro del EDA ni se eliminan variables por su asociación univariada.

## Hipótesis H-IMC-01

**Registrada el 10/12/2026, propuesta aceptada por David; pendiente de contraste y revisión
del equipo.** Este apartado es la referencia del diseño experimental propuesto, no un resultado.

**Hipótesis:** estimar el IMC ausente con la mediana de pacientes de edades parecidas podría
reducir el error respecto a utilizar una única mediana general. La asociación observada entre
edad e ictus no prueba que la edad permita estimar mejor el IMC. No se supone proporcionalidad
entre edad e IMC ni se utiliza una regla de tres.

Comparación acordada como propuesta:

1. **Referencia:** mediana general, ajustada solo con entrenamiento.
2. **Candidata prioritaria:** mediana por grupos de edad; si un grupo carece de suficientes
   IMC conocidos, recurrir a la mediana general de entrenamiento.
3. **Alternativa posterior:** KNN, que estima a partir de varios pacientes similares, solo
   si el tiempo y coste de implementación se justifican. No se incorpora como requisito del EDA.

Mantener el mismo indicador de ausencia original (1=ausente, 0=disponible) al comparar
imputaciones, para no confundir su efecto con el del método. No utilizar `stroke` ni `id`
para estimar el IMC. Las demás variables deben estar disponibles al introducir un paciente.

Protocolo a formalizar en #12 y los experimentos de modelado, sin ejecutarlo en #8:

- Definir grupos, soporte mínimo, variables y, si procede, parámetros de KNN antes de comparar;
  ajustar sus estadísticas y escalas exclusivamente con entrenamiento.
- Dentro de entrenamiento, ocultar temporalmente parte de los IMC conocidos **antes** de
  ajustar cada imputador. Conservar aparte sus valores reales para medir el error; nunca
  permitir que el valor ocultado intervenga en la mediana o los vecinos que lo estiman.
- Usar las mismas máscaras y semillas registradas en todos los métodos. Medir el error
  absoluto medio: promedio de la diferencia absoluta entre IMC estimado y conocido,
  en kg/m²; informar también por grupos de edad y cuántos casos se evaluaron.
- Comparar después el clasificador usando validación y las mismas condiciones de entrenamiento;
  una menor diferencia al estimar IMC no garantiza mejor detección de ictus. No elegir
  únicamente por el error de imputación ni consultar el test para seleccionar alternativas.
- La ocultación de valores conocidos no reproduce necesariamente el mecanismo de los
  valores realmente ausentes. No presentar esa prueba como reconstrucción clínica validada.

David mantiene #12/#13; los experimentos de modelado se coordinan con Carolay. No se
reasignan tareas ni se da por aprobado el contrato completo. Si no se observa una mejora
útil y reproducible que justifique complejidad, mantener el método sencillo.

## Cómo verificar y reproducir

1. **Versión:** rama `feat/8-exploratory-data-analysis`, con la revisión de `main` que integra #14.
   `git status --short --branch` solo lee el estado. No descartar trabajo al cambiar de rama.
2. **Entorno:** desde la raíz, `uv sync --frozen`. Usa el lockfile existente y escribe `.venv/`;
   puede descargar dependencias. Jupyter/VS Code con kernel compatible permite abrir las celdas;
   `task eda:run` no requiere Jupyter. NumPy y Matplotlib se declaran directamente en
   `pyproject.toml`; sus versiones resueltas se conservan en `uv.lock`.
3. **Datos y reserva:** seguir `docs/particion.md`. CSV y manifiesto deben corresponderse.
   `task data:fetch` solo descarga si falta la copia válida. El EDA falla si falta el manifiesto;
   no crea otro reparto para eludir errores. Se utiliza el manifiesto compartido de #14,
   comprobando su identidad contra el CSV local sin modificar ninguno de los dos.
4. **Leer:** `task nb:read FILE=notebooks/01_eda.ipynb` solo lee código y texto, sin imágenes
   codificadas ni datos individuales. No entrena ni llama a servicios de IA.
5. **Ejecutar:** `task eda:run` llama a `python -m src.eda`. La función `run_notebook`
   lee las celdas en UTF-8 y las ejecuta en orden, con variables nuevas por ejecución.
   Las pruebas llaman a la misma función: no mantienen otro bucle ejecutor.
   El notebook selecciona entrenamiento para todos los agregados.
   Escribe o reemplaza el JSON agregado y los cuatro SVG en `reports/`; no modifica CSV,
   manifiesto ni salidas del notebook. Debe mostrar los resultados anteriores.
6. **Inspeccionar:** abrir notebook y figuras; comprobar entrenamiento, clases reales,
   denominadores y tasas omitidas. Los histogramas se normalizan dentro de cada clase real,
   no respecto a todos los pacientes. La unidad de glucosa no está confirmada.
7. **Tests:** `uv run pytest -q tests/test_eda_notebook.py` ejecuta datos sintéticos aislados.
   Valores centinela en validación/test no deben aparecer en los resultados; también comprueba
   mediana, nulos y tasas contra cálculos independientes de entrenamiento, además de huellas,
   figuras y supresión de desgloses pequeños. Un control adicional compara los artefactos
   versionados con el notebook y lockfile actuales: cambiar fuentes sin regenerar `reports/`
   debe fallar, sin necesitar el CSV real en CI. El control también compara la huella del
   ejecutor y del manifiesto compartido. `scikit-learn_partition` identifica la versión
   registrada al crear la partición; si difiere de la instalada, el cargador avisa y valida
   los índices antes de permitir su lectura, sin regenerar ni reescribir.
   No se usan pacientes reales en CI.
   `task check` añade el resto de la puerta local; no dispara CI remoto ni publica.
8. **Si falla:** detenerse ante discrepancias de identidad; no borrar el manifiesto.
   Si cambia #14 tras revisión, adaptar y repetir el EDA. El CI de #64 no verifica los cambios
   nuevos de #8. No se ha evaluado un modelo ni una capacidad médica futura.

Verificación local de la revisión sincronizada del 11/12: `task check` correcto con
106 tests (84 de la base y 22 del ejecutor/EDA). Es evidencia local de macOS arm64;
el CI debe comprobarse aparte para el commit publicado en la PR. No sustituye Windows nativo.

El CSV sigue excluido de Git; solo se comparte el manifiesto de posiciones y metadatos.
La selección de entrenamiento evita usar los predictores
reservados en el análisis; el cargador de #14 sí comprueba etiquetas para validar la
estratificación. Se lee el CSV como texto y se interpretan los tipos numéricos después de
seleccionar entrenamiento; ni siquiera se infieren tipos a partir de los predictores reservados.
Esta distinción no equivale a un control físico de acceso al test.

## Comprobación de codificación y Windows

1. En la misma rama y con el entorno preparado, ejecutar
   `uv run pytest -q tests/test_eda_runner.py tests/test_eda_notebook.py -k cp1252`.
   Esperado: tres casos correctos. Simula cp1252 como codificación predeterminada de las
   operaciones de texto sin `encoding`, comprueba el fallo previo y usa solo datos sintéticos.
   Escribe únicamente temporales y cachés locales; no publica ni envía datos.
2. Para la comprobación nativa, Carolay puede ejecutar en Windows `task check`, desde la
   raíz y con los requisitos del README. Se espera éxito, sin pedir regenerar un notebook
   intacto. Si falla, conservar los archivos y compartir el error y la codificación mostrada
   por `uv run python -c "import locale; print(locale.getpreferredencoding(False))"`.
3. La simulación local no certifica una ejecución nativa de Windows ni identidad visual
   universal de SVG entre sistemas. La verificación nativa sigue pendiente hasta recibir
   evidencia de esa máquina; la codificación explícita no modifica la configuración del sistema.

## Finales de línea reproducibles (#73)

Los cuatro SVG y el resumen JSON se escriben en UTF-8 con LF explícito (`newline="\n"`).
Sin ese parámetro, Windows convierte los saltos de línea a CRLF al escribir: cambian los
bytes y sus hashes aunque el gráfico sea el mismo. Se conservan `reports/` versionado y
`figures_sha256` calculado sobre los bytes reales; no se ocultan diferencias normalizando
el hash. No cambian los cálculos, las figuras ni la supresión de grupos pequeños.

Verificación de la corrección:

1. **Versión y requisitos:** usar `main` a partir de la PR #80, con
   el entorno del README y el mismo CSV/manifiesto compartido. `git status --short --branch`
   solo consulta el estado. Para comprobar limpieza, partir de `reports/` sin cambios;
   no descartar modificaciones propias.
2. **Regresión sintética:** `uv run pytest -q tests/test_eda_notebook.py -k crlf`.
   Esperado: dos casos correctos. Simula la conversión de texto a CRLF mediante I/O real,
   comprueba primero que la simulación funciona y después compara SVG/JSON byte a byte
   con una ejecución normal. Solo escribe temporales y cachés locales; no envía datos.
3. **Windows nativo:** ejecutar `task eda:run` dos veces. Reemplaza únicamente
   los agregados de `reports/`, no CSV/manifiesto ni notebook; no publica ni entrena modelos.
   Después ejecutar `git status --short -- reports/` (solo lectura). Esperado: salida vacía.
   **`git diff` no sirve como señal aquí:** `.gitattributes` normaliza a LF antes de comparar,
   así que un cambio de solo-CRLF deja `git diff --exit-code -- reports/` en éxito y sin
   salida, que es justo el defecto que este paso comprueba. Ejecutar también `task check`;
   debe pasar. Esto no autoriza aprobar ni integrar la PR.
4. **Si falla:** conservar los ficheros regenerados y comunicar versiones de Python, sistema
   y dependencias, y qué archivo cambia. No regenerar el manifiesto ni aceptar hashes nuevos
   para ocultar la discrepancia. Las fuentes tipográficas y otras diferencias entre
   plataformas requieren investigación propia: este apartado cubre los saltos de línea y el
   redondeo de las correlaciones, no la identidad visual de los SVG entre sistemas.

Evidencia local del 16/12/2026 (macOS arm64): ambos casos fallaron por CRLF antes del cambio
y pasaron después. Dos ejecuciones aisladas con el CSV verificado, seleccionando solo train
para los agregados, produjeron resultados idénticos: los cuatro SVG conservaron sus bytes y
el JSON cambió únicamente en `notebook_source_sha256`, por la edición del código fuente.
CSV y manifiesto originales permanecieron intactos.

Verificación en Windows nativo del 16/12/2026 (Python 3.12.10, AMD64, Windows 11; numpy 2.5.5,
pandas 3.1.2, scipy 1.18.1, scipy-openblas 0.3.34.237.2): los cuatro SVG salieron byte a byte
idénticos a los de macOS —  `figures_sha256` sin cambios, y ese hash se calcula con
`read_bytes()`— y dos ejecuciones seguidas dieron el mismo sha256. Es decir, la corrección de
los saltos de línea queda confirmada en la plataforma que la motivó. El resumen sí difirió, en
tres valores de `pearson_r`, por la causa que trata el apartado siguiente.

## Correlaciones redondeadas (#73)

`pearson_r` se publica redondeado a cuatro decimales. La correlación sale de una reducción de
sumas, cuyo orden depende de la implementación de BLAS, así que dos plataformas obtienen
valores que difieren en 1-2 ULP para los mismos datos: `age` dio `0.24253882020253717` en
macOS arm64 y `0.24253882020253714` en Windows x86-64. Con `reports/` versionado, esa
diferencia de ~3·10⁻¹⁷ ensucia el repositorio sin que haya cambiado ningún dato, y no la
arregla fijar los saltos de línea.

El resto del resumen no necesita ese trato: los conteos son enteros, los porcentajes ya se
redondean a dos decimales y las medianas son selección y suma exacta, sin reducción, idénticas
en cualquier plataforma. Redondearlas habría perdido información sin ganar reproducibilidad.

Queda un riesgo residual, común a cualquier precisión fija: un valor que cayera justo en la
frontera de redondeo podría todavía diferir entre plataformas. No se ha observado, y cubrirlo
exigiría renunciar a versionar `reports/` o a publicar `figures_sha256`, que son las otras dos
salidas que #73 consideró.

## Qué acredita la huella del notebook (#86)

`notebook_source_sha256` acredita **el notebook que el ejecutor interpretó en esa ejecución**,
no una ruta fija. `src/eda.py` publica en el espacio de nombres `__notebook_path__`, la ruta
resuelta del fichero que está ejecutando, y la celda del resumen hashea ese fichero:

```python
notebook_path = Path(globals().get("__notebook_path__", ROOT / "notebooks/01_eda.ipynb"))
```

Antes leía la ruta del repositorio pase lo que pase, así que `run_notebook(Path("otro.ipynb"))`
publicaba un informe que declaraba la huella del notebook intacto mientras los números venían
de otro fichero. Una huella que puede señalar a un fichero distinto del ejecutado no acredita
nada, y es justo lo que permite afirmar semanas después con qué código se obtuvieron los
agregados publicados.

Al ejecutar las celdas a mano en Jupyter nadie inyecta esa variable, así que la celda recurre
a la ruta del repositorio, que es la correcta en ese caso. Quien renombre `__notebook_path__`
debe cambiar las dos partes: es un contrato entre el ejecutor y el notebook, documentado en el
docstring de `run_notebook`.

La huella se calcula sobre las celdas ya interpretadas —  tipo y fuente de cada una, también
las de texto— y no sobre los bytes del `.ipynb`, así que no depende de sus finales de línea.
Las de `src/eda.py` y `uv.lock` tampoco, desde #85. Esto cierra un error, no un ataque: una
celda que reescriba la variable inyectada puede seguir mintiendo.
