# Validación cruzada del baseline · #18

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Qué comprueba

Evalúa cinco entrenamientos del mismo baseline para observar la variación de sus métricas
dentro de train. No elige modelos, hiperparámetros, imputación o umbral. Contrato:
[propuesta OpenSpec](../openspec/changes/cross-validate-logistic-baseline/proposal.md).

La fuente de datos es exactamente `src.baseline.load_groups(...)["train"]`, con las mismas
filas, columnas, tipos y orden que el baseline. Ese cargador lee el CSV completo, comprueba
su identidad mediante `load_split` y selecciona también validación externa. #18 solo entrega
train al entrenamiento y las métricas: leer/seleccionar reservas no significa usarlas para
ajustar o evaluar. No crea otro reparto externo ni modifica el manifiesto compartido.

Dentro de train se forman cinco grupos estratificados (conservan aproximadamente la proporción
de `stroke`), con mezcla y semilla de `src.split.SEED`. En cada ronda, cuatro grupos ajustan
un Pipeline nuevo y el quinto comprueba. Cada paciente se comprueba una sola vez.
El Pipeline aprende su propia mediana de IMC, escalas y clasificador solo con sus cuatro grupos;
no se imputa todo train antes de dividir. Se requiere un mínimo de cinco pacientes por clase.

Las pruebas reutilizan los pacientes inventados de `tests/test_baseline.py`, sin CSV real,
servicios o red. Comprueban identidad exacta de entrada y que alterar los predictores de
validación externa/test sintéticos no cambia el train ni las métricas de CV. Otra prueba
inspecciona las medianas y escalas aprendidas en cada ronda, no solo el resultado final.

## Configuración y lectura de resultados

El constructor y la evaluación proceden de `src/baseline.py`: `median`, ponderación
`balanced`, hasta 1000 iteraciones y semilla 42. El comando declarará los parámetros
efectivos del clasificador, sin otra configuración de regresión logística mantenida aquí.

El umbral por defecto procede de `src.baseline.THRESHOLD` (0,5). Se puede suministrar otro
mediante `--threshold` o `task model:cv THRESHOLD=<valor>`, siempre finito entre 0 y 1.
No se busca un valor mejor. Usar uno elegido en #17 exige registrar su procedencia y tratar
el resultado como otra configuración, no como evaluación independiente de esa selección.
La igualdad entre probabilidad de `stroke=1` y umbral se clasifica como positiva.

`folds` contiene cinco entradas con `fold`, `n_fit`, `n_check` y las métricas comunes:
`recall`, `precision`, `f1`, `roc_auc`, `threshold`. `summary` contiene `mean` y `std` de
recall y F1. Todas las métricas están entre 0 y 1; recall/precision/F1 se refieren a
`stroke=1` observado, no a riesgo futuro. Los promedios dan el mismo peso a cada ronda,
sin redondear previamente. La desviación usa divisor cinco (`ddof=0`); para expresarla
en puntos porcentuales, multiplicar por 100. No es un intervalo de confianza ni el error
entre pacientes. Los entrenamientos de las cinco rondas se solapan.

Ante falta de convergencia o una métrica no finita no habrá resumen parcial ni ceros
inventados. Las pruebas provocan convergencia insuficiente en el clasificador real y
verifican que se alcanza ese componente; una excepción de preparación no contaría como
prueba del fallo de convergencia. Los mensajes públicos no reproducen datos de pacientes.

Esta ejecución no guarda pacientes, probabilidades individuales o modelos, no llama a
MLflow y **no cuenta entre los cinco experimentos mínimos registrados**. La ruta de
registro sigue siendo #27, de Caro. No crea el modelo final ni sus grupos de imputación.

## Cómo comprobarlo, paso a paso

1. **Versión:** rama `feat/18-implement-baseline-cv`, desde `fdc0853` de main, con los cambios
   de esta entrega. `git status --short --branch` solo lee: no descartar cambios ajenos.
   Mientras no se publique, la revisión corresponde al estado local y sus hashes registrados.
2. **Requisitos:** Python 3.12 y herramientas del README, con dependencias de `uv.lock`.
   Si falta entorno, `uv sync --frozen` escribe `.venv` y puede descargar dependencias.
   Los tests no necesitan CSV real, MLflow, TensorFlow en ejecución ni servicios externos.
3. **Pruebas sintéticas:** `uv run pytest -q tests/test_cross_validation.py`. Se esperan tests
   correctos de identidad de entrada, aislamiento por ronda, reproducibilidad, umbral y errores.
   Escriben fixtures/cachés temporales locales; no alteran reservas reales ni envían datos.
4. **Datos para la ejecución real:** disponer del CSV verificado y del manifiesto compartido
   de #14. No generar otra reserva. Si están en otra copia del repositorio, pasar sus rutas
   verificadas con `CSV=<ruta>` y `MANIFEST=<ruta>` al siguiente comando. No copiar `.env`,
   pacientes o artefactos indiscriminadamente al entorno de revisión.
5. **Ejecutar:** `task model:cv`. Si se aportan rutas, por ejemplo:
   `task model:cv CSV="ruta con espacios/stroke.csv" MANIFEST="ruta con espacios/manifest.json"`.
   Sustituir esas rutas ilustrativas por las verificadas en el paso anterior. Lee los archivos
   y entrena cinco modelos en memoria; no publica, persiste modelos ni calcula métricas de test.
   Se espera un JSON con `n_train`, `config`, cinco `folds` y `summary` de recall/F1. Comprobar
   `median`, umbral 0,5, semilla 42, cinco rondas y parámetros comunes del clasificador.
6. **Umbral suministrado:** `task model:cv THRESHOLD=0.75`, con las mismas rutas si hacen falta.
   La configuración y las cinco rondas deben declarar 0,75. Es una comprobación distinta,
   no selección del umbral ni recomendación de usarlo. El valor cero también es admisible.
   No redondear un umbral de #17 para copiarlo: usar su valor completo asociado a la versión.
7. **Fallo seguro:** `task model:cv THRESHOLD=2` debe fallar sin imprimir un resumen parcial.
   No descartar el error: distinguir acceso/identidad de CSV/manifiesto, etiquetas, esquema,
   soporte insuficiente y fallo en una ronda. Confirmar recursos y versión antes de corregir;
   nunca regenerar el manifiesto, cambiar la semilla o debilitar tests para forzar éxito.
8. **Puerta completa:** `task check`, validación OpenSpec estricta y `git diff --check` deben
   pasar. Solo controles locales; npx puede consultar caché/red. No autorizan commit, push,
   aprobación, merge o cambios de tarjetas. CI remoto debe comprobar la revisión publicada.

La CLI imprime JSON ASCII con precisión numérica completa, incluido el umbral, para no
confundir un valor redondeado con la configuración aplicada ni depender de la consola.
`task --summary model:cv` describe alcance y parámetros sin ejecutar entrenamiento.

## Evidencia local ejecutada · 16/12/2026

Fuente de estos resultados: dos ejecuciones idénticas del comando anterior sobre las
**3066 filas de train** compartido, macOS arm64, usuario no root, Python 3.12.11,
scikit-learn 1.9.1, NumPy 2.5.5 y pandas 3.1.2. No son resultados de validación externa/test.
Configuración: `median`, `balanced`, semilla 42, cinco rondas, umbral 0,5, regresión logística
`solver="lbfgs"`, `C=1.0`, `tol=0.0001`, `max_iter=1000`; restantes parámetros efectivos
del constructor común de la revisión indicada, reproducibles con ese lockfile.

| Ronda | Ajuste | Comprobación | Recall | Precision | F1 | ROC-AUC | Umbral |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2452 | 614 | 0,733333 | 0,134146 | 0,226804 | 0,812100 | 0,5 |
| 2 | 2453 | 613 | 0,766667 | 0,141975 | 0,239583 | 0,843110 | 0,5 |
| 3 | 2453 | 613 | 0,800000 | 0,142857 | 0,242424 | 0,848771 | 0,5 |
| 4 | 2453 | 613 | 0,766667 | 0,149351 | 0,250000 | 0,850943 | 0,5 |
| 5 | 2453 | 613 | 0,896552 | 0,146893 | 0,252427 | 0,910132 | 0,5 |

Resumen calculado antes de redondear:
- Recall: media **0,7926436781609195**, desviación **0,05606839527875422**.
- F1: media **0,24224777678698706**, desviación **0,00904824982855918**.

El recall medio es 79,26 %, con dispersión de 5,61 puntos porcentuales entre estas rondas.
No demuestra rendimiento clínico, equivalencia de imputaciones o una precisión mínima útil;
no se usó para escoger otro umbral. No se compara directamente con el resultado de #17:
aquél usa validación externa y un umbral seleccionado distinto.

Identidad de la ejecución: base de código `fdc08535724a85d6aa8eafa4988a945321da8923`, más
`src/cross_validation.py` aún sin commit, identificado por SHA256. Se conservan aquí hashes
para verificar la instantánea, no pacientes ni artefactos ajustados:

| Recurso | SHA256 |
|---|---|
| CSV | `644d473b05d2797006bd94865e4f8bb057f0c721617911613c82c8fcfc707420` |
| Manifiesto compartido | `db4867b1a59dd43d96736815eec1223f5130b981ca6a3e48a46216fa75a4691a` |
| `src/cross_validation.py` | `15ef0f6557ae8b2822fbeba2799dc683a45a757c7dd6e716976aa7beafabd8c3` |
| `src/baseline.py` | `15ae31a4ad48647eebc4c86e5607218ba50548d2375b91a1cb080740fdf02daa` |
| `src/preprocess.py` | `4d574fb4500505b12852d49deea76cab9f6dab6ad0b4445f3b771fde1e3126e2` |
| `uv.lock` | `13e423bf7ab7632a6d320305d5896953b5bd3760525e9c1b554e3be3a3273cfa` |

CSV y manifiesto conservaron hash, fecha e inodo antes/después de ambas ejecuciones.
La implementación no guarda modelos ni sustituye el paquete futuro de #27. Windows/Linux
nativos y CI del commit de esta entrega no se han ejecutado todavía; el CI anterior del
plan no verifica este código nuevo. Publicación y revisión de Caro pendientes.
