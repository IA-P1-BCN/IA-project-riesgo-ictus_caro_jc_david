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

`src/cross_validation.py` ofrecerá `cross_validate_baseline(X_train, y_train)` y
`run_cross_validation(csv_path, manifest_path)`, más CLI `python -m src.cross_validation`.
Cada ronda construirá un Pipeline nuevo mediante `src.baseline.build_baseline`, llamará
a `fit_baseline` para exigir convergencia y reutilizará `evaluate` para las cinco métricas.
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

### Carga exclusiva de train sin duplicar la reserva

Reutilizar `src.split.load_split` y sus constantes de rutas, no generar índices externos.
Esa función comprueba hash e integridad del CSV y etiquetas de todas las reservas: no
prometer que nunca lee bytes de test. La garantía es no transformar, ajustar o puntuar
sus pacientes para esta evaluación. Leer tabla como texto, seleccionar posiciones de
train ordenadas y solo entonces convertir sus etiquetas/predictores numéricos.
Reutilizar `CONTINUOUS` y `BINARY` del preprocesador, sin mantener otro catálogo.

No usar `load_groups` del baseline: también prepara validación externa, innecesaria aquí.
El nuevo cargador es específico de train; no modifica el cargador de #16 ni su contrato.
Dos regresiones con datos sintéticos distinguirán corrupción real de identidad (error)
de cambios coherentes en las reservas externas (mismas métricas con identidad actualizada).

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

### Umbral fijo de referencia, no selección

Reutilizar `THRESHOLD` de #16, actualmente 0,5. No importar en las cinco rondas un umbral
elegido posteriormente ni presentar resultados con otro umbral como el mismo experimento.
Si ese contrato cambia posteriormente, reconciliar esta propuesta antes de comparar resultados.

## Risks / Trade-offs

- Deriva del baseline compartido → #69 ya integrada y comprobada; importar sus funciones
  y parámetros, sin mantener una implementación paralela o ampliar #18 para modificar #16.
- Cambios simultáneos en README/Taskfile → añadir solo enlace/comando propios al implementar,
  revisar el diff tras fetch y conservar las aportaciones de Caro.
- Muy pocos positivos → exigir cinco por clase y mostrar dispersión sin prometer estabilidad
  clínica. No cambiar semilla para obtener mejores resultados.
- Lectura del CSV para integridad → explicitar la diferencia entre verificar el archivo y
  utilizar sus pacientes reservados. Probar no interferencia y no prometer aislamiento físico.
- Automatización de Projects no verificada → tarjeta observada en In progress; no instalar
  configuración o credenciales ni afirmar transiciones automáticas dentro de esta entrega.

## Migration Plan

No hay migración de datos ni servicios. La dependencia ya está integrada; implementar #18
cuando se solicite aplicar el plan, validar localmente y pedir publicación/revisión por separado.
Un fallo detiene la
ejecución sin modificar reservas: no necesita restaurar modelos o registros remotos.

## Verification

1. **Plan actual:** rama `feat/18-baseline-cross-validation`, actualizada a `1229048`. Leer propuesta,
   especificación y tareas; contrastar estrategia con `docs/agents/acuerdos.md` y comprobar
   que #69 está integrada y que se reutilizan sus funciones, sin duplicarlas.
2. **Herramientas:** Python 3.12 y dependencias del lockfile, task, uv, Node/npx, ShellCheck
   y Gitleaks. `uv sync --frozen` solo si falta entorno: escribe .venv y puede descargar.
   Las validaciones del plan pueden reutilizar un entorno existente de ese lockfile.
3. **Ahora:** `task check`, OpenSpec estricto y `git diff --check` deben pasar; no entrenan
   con datos reales ni publican cambios. Los tests solo escriben temporales/cachés locales.
4. **Tras implementación, no disponible aún:** `uv run pytest -q tests/test_cross_validation.py`
   verificará cobertura, no filtración, convergencia, umbral y agregación con pacientes sintéticos.
5. **Ejecución real futura:** con CSV verificado y manifiesto compartido disponible, ejecutar
   `task model:cv`. Lectura local y cinco ajustes, salida agregada; no escribe modelos, envía
   datos ni consulta métricas de validación externa/test. Se esperan cinco rondas y media/std
   finitas de recall/F1, no valores numéricos inventados antes de ejecutar.
6. **Ante fallo:** conservar error y confirmar revisión/entorno, identidad de CSV/manifiesto y
   dependencia integrada. No regenerar la reserva, relajar controles o cambiar semilla para pasar.
   CI debe comprobar el commit publicado por separado; validación del plan no verifica el código futuro.
