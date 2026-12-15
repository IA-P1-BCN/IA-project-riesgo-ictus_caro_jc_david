# Design

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Context

Motivación y límites en [proposal.md](proposal.md); comportamiento comprobable en
[la especificación](specs/baseline-cross-validation/spec.md). #18 está asignada a David,
con revisión de Caro. Base actual `1229048`, tras avance directo desde `5e550a3`: preprocesado,
acuerdo median, correcciones Windows y baseline de #69 integrados. No se copia ni modifica #16.

La interfaz integrada de #69 ofrece `build_baseline`, `fit_baseline` y `evaluate` como puntos de
reutilización. Su constructor usa `median`, `class_weight="balanced"`, `max_iter=1000`,
semilla de `src.split.SEED` y restantes valores predeterminados de LogisticRegression;
`evaluate` usa umbral 0,5 y comparación `>=`. No son una segunda configuración que
mantener aquí: se importarán desde su fuente ya integrada y comprobada.
La corrección final separa `compute_metrics(y, probabilities, threshold)` de
`positive_probabilities(model, X)`; `evaluate` encadena ambas. Así se comparte el cálculo
con modelos de scikit-learn y salidas de una columna de Keras, sin implementar una red en #18.

## Goals / Non-Goals

**Goals:** ajustar cinco sistemas independientes, detectar filtraciones con pruebas de
comportamiento y generar evidencia agregada reproducible sobre train.

**Non-Goals:** reentrenar/guardar el modelo final, ejecutar la evaluación independiente
de test, revisar o implementar #16, elegir umbral de #17, comparar imputaciones o desplegar.

## Decisions

### Reutilizar el baseline en un bucle explícito

`src/cross_validation.py` ofrecerá `cross_validate_baseline(X_train, y_train, threshold=THRESHOLD)`
y `run_cross_validation(csv_path, manifest_path, threshold=THRESHOLD)`, más CLI
`python -m src.cross_validation --threshold <valor>` (argumento opcional).
Cada ronda construirá un Pipeline nuevo mediante `src.baseline.build_baseline`, llamará
a `fit_baseline` para exigir convergencia y reutilizará `evaluate` con el umbral recibido
para las cinco métricas.
Se validarán etiquetas 0/1, alineación y tamaño antes de dividir; los errores no imprimirán filas.

Alternativa: `cross_validate` con scorers predeterminados. Se prefiere bucle secuencial
porque permite reutilizar exactamente la evaluación y el control de convergencia comunes,
sin duplicar la regla del umbral ni aceptar silenciosamente NaN por una ronda fallida.
No se paraleliza: el baseline es pequeño y así se limita memoria y complejidad operativa.

### Separar antes de ajustar, con median por ronda

`StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)` opera sobre train en orden
estable de posiciones del manifiesto. Nunca se llama a fit/fit_transform antes de la división.
Pipeline incluye el preprocesado; sus medianas y escalas cambian legítimamente por ronda.
Se usan etiquetas para estratificar, no para calcular estadísticas de preprocesado.

Alternativa rechazada: imputar todo train una sola vez. Filtraría información del grupo
de comprobación hacia el ajuste, aunque el preprocesador no consultase stroke.
No se fusionan objetos ni se promedian medianas para crear un modelo final en #18.

### Carga común del baseline, utilizando solo train

Reutilizar `src.baseline.load_groups(csv_path, manifest_path)["train"]` tal cual, sin otro
cargador, catálogo de conversión o parámetro nuevo en #16. Delega identidad en `load_split`,
ordena posiciones y separa predictores/etiquetas. La CV recibe únicamente ese X/y de train.

El cargador lee el archivo completo y selecciona también validación externa; esa preparación
no es ajuste ni evaluación. #18 no transforma ni puntúa las filas reservadas con el modelo.
Se retira la alternativa inicial de un cargador específico: duplicaría la ruta de datos
del baseline sin un requisito de aislamiento físico que lo justifique.

Una prueba interceptará la entrada a la CV y exigirá igualdad de X (columnas, orden, tipos,
valores e índice) e y con `load_groups(...)["train"]`. Otras dos regresiones distinguirán
identidad corrupta (error) de cambios coherentes en reservas externas (mismos resultados
con identidad actualizada y train/pertenencias constantes). No se regenera la reserva real.

### Estadísticos y metadatos explícitos

El resultado incluirá `folds` (número, tamaños y cinco métricas), `summary` (recall/F1 con
`mean` y `std`) y configuración (`n_splits`, semilla, imputación, umbral y parámetros efectivos
del clasificador). Identidad del CSV/manifiesto, versiones de paquetes y revisión del código
acompañarán la evidencia agregada documentada; no se guardan observaciones ni objetos ajustados.

Usar media aritmética por ronda y `np.std(ddof=0)`. Describe la dispersión de estas cinco
rondas concretas; no es error estándar, desviación entre pacientes ni intervalo de confianza.
Alternativa: `ddof=1`; también sería una convención posible, pero se fija ddof=0 para no
mezclar ambas. Las cinco rondas tienen entrenamientos solapados: no son cinco experimentos
independientes. No se agrupan todas las predicciones para sustituir el promedio por otra métrica.

### Umbral como parámetro declarado, no selección

Importar `THRESHOLD` de #16, actualmente 0,5, como valor predeterminado. Admitir `threshold`
en las funciones y `--threshold` en CLI, trasladado por `task model:cv THRESHOLD=<valor>`.
Validar antes del primer ajuste un número finito entre 0 y 1, sin booleanos; pasar el mismo
valor a `evaluate` en las cinco rondas y declararlo en configuración y métricas de salida.

Permitir un parámetro no selecciona su valor: #18 no busca ni recomienda umbrales a partir
de sus rondas. Si #17 elige uno con validación externa, se puede suministrar sin replanificar,
registrando procedencia y distinguiendo esa ejecución de la referencia 0,5. Cambiar umbral
no cambia las probabilidades/ROC-AUC del modelo, pero puede cambiar recall, precision y F1.

Probar varios umbrales y escoger el mejor mirando esta CV sería selección, fuera de #18.
Una ejecución con umbral elegido previamente es una comprobación descriptiva, no evidencia
independiente de toda la selección; el test final continúa reservado. Se sustituye la
restricción inicial de umbral fijo, innecesaria para impedir selección dentro del comando.

### Relación con MLflow y los experimentos mínimos

MLflow ya existe en el proyecto; no se añade otro almacén ni registro en #18. La ruta de
registro de experimentos es #27 (`src/train.py`, responsabilidad de Caro). Esta CV y sus
cinco rondas no cuentan entre los cinco experimentos mínimos registrados del proyecto.
Se mantienen las cinco métricas comunes por ronda para trazabilidad, sin presentar una
evaluación local como ejecución registrada o un paquete promovido.

## Risks / Trade-offs

- Deriva del baseline compartido → #69 ya integrada y comprobada; importar sus funciones
  y parámetros, sin mantener una implementación paralela o ampliar #18 para modificar #16.
- Cambios simultáneos en README/Taskfile → al implementar, sustituir la fila del plan de #18
  por la guía, no añadir otra; conservar límite de 60 líneas y las aportaciones de Caro.
  Añadir solo el comando propio y revisar el diff tras fetch.
- Muy pocos positivos → exigir cinco por clase y mostrar dispersión sin prometer estabilidad
  clínica. No cambiar semilla para obtener mejores resultados.
- Lectura del CSV para integridad → explicitar la diferencia entre verificar el archivo y
  utilizar sus pacientes reservados. Probar no interferencia y no prometer aislamiento físico.
- Automatización de Projects no verificada → tarjeta observada en In progress; no instalar
  configuración o credenciales ni afirmar transiciones automáticas dentro de esta entrega.

## Migration Plan

No hay migración de datos ni servicios. La dependencia ya está integrada; implementar #18
cuando se solicite aplicar el plan, validar localmente y pedir publicación/revisión por separado.
Un fallo detiene la ejecución sin modificar reservas: no necesita restaurar modelos o registros remotos.

## Verification

1. **Plan actual:** rama `feat/18-baseline-cross-validation`, actualizada a `1229048`. Leer propuesta,
   especificación y tareas; contrastar estrategia con `docs/agents/acuerdos.md` y comprobar
   que #69 está integrada, se reutiliza load_groups sin duplicarlo y el umbral es declarable,
   con 0,5 por defecto y sin selección interna. Comprobar la exclusión de los experimentos MLflow.
2. **Herramientas:** Python 3.12 y dependencias del lockfile, task, uv, Node/npx, ShellCheck
   y Gitleaks. `uv sync --frozen` solo si falta entorno: escribe .venv y puede descargar.
   Las validaciones del plan pueden reutilizar un entorno existente de ese lockfile.
3. **Ahora:** `task check`, OpenSpec estricto y `git diff --check` deben pasar; no entrenan
   con datos reales ni publican cambios. Los tests solo escriben temporales/cachés locales.
4. **Tras implementación, no disponible aún:** `uv run pytest -q tests/test_cross_validation.py`
   verificará paridad de entrada con el baseline, cobertura, no filtración, convergencia,
   umbral por defecto/personalizado/inválido y agregación con pacientes sintéticos.
5. **Ejecución real futura:** con CSV verificado y manifiesto compartido disponible, ejecutar
   `task model:cv`. Lectura local y cinco ajustes, salida agregada; no escribe modelos, envía
   datos ni consulta métricas de validación externa/test. Se esperan cinco rondas y media/std
   finitas de recall/F1, no valores numéricos inventados antes de ejecutar. Una ejecución
   adicional con `THRESHOLD=<valor>` debe declarar ese mismo valor en las cinco rondas;
   no usar esta opción para elegirlo mirando los resultados de CV ni acceder al test.
6. **Ante fallo:** conservar error y confirmar revisión/entorno, identidad de CSV/manifiesto y
   dependencia integrada. No regenerar la reserva, relajar controles o cambiar semilla para pasar.
   CI debe comprobar el commit publicado por separado; validación del plan no verifica el código futuro.
