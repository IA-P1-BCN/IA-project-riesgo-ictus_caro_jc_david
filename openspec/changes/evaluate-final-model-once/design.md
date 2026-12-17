# Design

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Estado de implementación y evidencia en `docs/evaluacion-final.md`. Caro aprobó la base
`8ab75fd`; esa aprobación no incluye automáticamente cambios posteriores ni autoriza la
evaluación real.

## Context

Ver motivación en [proposal.md](proposal.md) y contrato en
[la especificación](specs/final-model-evaluation/spec.md). Base inspeccionada: `343d950`,
con #94, #96, #97 y #98 integradas. #30 y #31 siguen abiertas al preparar este plan.

Actualización de integración: rama sincronizada posteriormente por avance rápido hasta
`ae15bd7`, que integra #99 y cierra #30/#31. El README selecciona `red-optuna`; no cambia
el contrato del evaluador. El paquete original y su `run_id` completo no están disponibles
en los almacenes locales inspeccionados; la evaluación real sigue sin ejecutarse.

Actualización del 17/12: #100 y #102 ya integradas en `9e93137`. El paquete está versionado y
el autor ha publicado el Run ID completo en `docs/experimentos.md`. Se prepara
`reports/final_selection.json` con la decisión previa, el ID original y los hashes del
paquete. Quedan el registro de esa ficha con permiso, revisión/Windows y autorización
específica para consultar el test. No se implementa la mejora automática #101, descartada.

Actualización tras la revisión de #103: la ficha ya quedó registrada en `8ab75fd`; Caro
aprobó ese commit y comprobó Windows nativo. Se completa la tarea preparatoria 5.2 con esa
evidencia, diferenciando cualquier ajuste posterior. Ambos `git show` de `_selection`
deben convertir `OSError`/`CalledProcessError` al mismo error seguro; el segundo mantiene
salida binaria y comparación exacta, sin decodificar ni eliminar saltos de línea.

- `src/model_package.py` ya implementa `load_package(path) -> ModelPackage`,
  `predict(package, X: pd.DataFrame) -> dict` y `partition_identity(manifest) -> dict`.
  `predict` transforma los diez predictores con el preprocesador ajustado y devuelve
  `predictions`, `version`, `threshold` y avisos; no entrena. Su resultado por fila incluye
  `row`, `class`, `probability` y `warnings`.
- `src/baseline.py:compute_metrics(y, probabilities, threshold)` calcula las cinco métricas
  comunes; `load_groups` solo devuelve train/validation y no debe ampliarse para exponer test
  a los consumidores de entrenamiento.
- `src/split.py:load_split` valida CSV/índices, incluyendo etiquetas para estratificación;
  no equivale a una barrera física de acceso al test. No se regenerará el manifiesto.
- `src/train.py:train` entrena y elige umbral: no sirve como evaluador del paquete final.
   `src/experiments.py:collect_runs` exporta todas las ejecuciones FINISHED de `ictus`
  suponiendo métricas de validación. Mezclar allí el test contaminaría esa tabla.
- Los paquetes y MLflow son locales e ignorados por Git. No se ha comprobado la disponibilidad
  del paquete que Caro elija. El CSV de experimentos no sustituye al modelo original.

## Goals / Non-Goals

**Goals:** preparar código y tests sintéticos independientes del modelo finalmente elegido;
reutilizar fuentes de verdad de #27; conservar agregados sin repetir la consulta del test;
fallar de forma conservadora ante interrupciones o identidades distintas.

**Non-Goals:** elegir la candidata, fijar la regla #31, implementar desbalance, reentrenar,
añadir observabilidad, modificar API, redactar el informe #45 o hacer permutaciones de #46.
No se ejecuta la evaluación real al aplicar las tareas de preparación.

## Decisions

### 1. Contrato de entrega, sin acoplarse a una candidata

La decisión de selección de Caro debe quedar en README mediante un commit anterior a la
evaluación real. #32 no prescribe cómo se comparan candidatas. Después de esa decisión,
David prepara una ficha JSON versionable (ruta explícita `--selection`) que referencia:

- `schema_version`, `decision_commit`, `source_run_id`, `package_version`;
- `package_files_sha256`: huellas del `config.json`, preprocesador y modelo originales;
- `alarm_metrics`: recall, precision, f1, roc_auc; `alarm_limit`: 0.05;
  `gap_definition`: train_minus_test; `alarm_comparison`: absolute_strictly_greater.

La ficha vincula la decisión con los bytes entregados; no duplica el valor del umbral ni
las métricas de validación, cuya autoridad sigue siendo `config.json`. Las identidades de
CSV/índices proceden del paquete y se contrastan con `partition_identity(load_split(...))`.
El commit que contiene la ficha también se registra y debe existir antes del intento final;
su contenido debe coincidir con la ficha en disco, sin cambios pendientes en ella. Registrar
la ficha no autoriza la evaluación: la revisión y el permiso específico son pasos separados.

Se prefiere este relevo a pedir a Caro un nuevo formato de paquete. No se requiere modificar
`src/train.py` ni los experimentos que está preparando. Una configuración de librerías distinta
se resuelve restaurando el entorno del paquete, no reentrenando el modelo después de elegirlo.
Solo se deserializan paquetes propios de procedencia comprobada: pickle ejecuta código.

### 2. Interfaz y orden de ejecución previstos

Nuevo módulo `src/final_evaluation.py`, con funciones separadas y comprobables:

- `preflight(selection_path, package_path) -> dict`: valida ficha, commits, hashes y paquete;
  no abre CSV, infiere, reserva ni escribe MLflow. Devuelve comprobaciones y pendientes,
  nunca declara por sí sola aprobado #31. Ruta del paquete por `MODEL_PACKAGE_DIR`.
- `evaluate_final(selection_path, *, csv_path, manifest_path, state_dir, tracking_uri,
  confirm_test=False) -> dict`: única entrada operativa con efectos; sin confirmación se
  rechaza antes de leer CSV. `state_dir` y almacén MLflow se acuerdan explícitamente.
- `publish_saved_result(state_path, *, tracking_uri) -> dict`: recupera solo el registro de
  agregados ya calculados; nunca abre CSV, carga modelos ni llama a `predict`.

La tarea futura `model:evaluate-final` queda en preparación por defecto. La ejecución real
requiere una opción explícita, no se conecta a `task check`, hooks, setup ni CI.

Orden de `evaluate_final` tras la autorización específica:

1. Validar ficha y cargar el paquete una vez mediante `load_package`; comprobar versiones.
2. Validar CSV/manifiesto con `load_split` y comparar identidad con el paquete. Seleccionar
   train/test por posiciones ordenadas del manifiesto, sin llamar a `load_groups`, sin
   remuestrear. Comprobar el hash de los bytes usados para construir la tabla contra el
   manifiesto, evitando aceptar otra lectura si el archivo cambia entre comprobaciones.
3. Reservar exclusivamente el intento en el registro designado, antes de inferir sobre test.
4. Llamar a `predict(package, X_train)` y `predict(package, X_test)` una vez por grupo.
   Separar `stroke` de X; pasar los diez predictores, no las 22 columnas transformadas.
5. Extraer las probabilidades en orden y usar `compute_metrics` con `package.threshold`.
   Verificar cardinalidad/clases del resultado; calcular matriz con etiquetas `[0, 1]`.
6. Calcular diferencias/avisos y guardar atómicamente solo agregados y procedencia local.
7. Registrar en MLflow sin tocar el paquete; guardar `run_id` y estado de publicación.
   No imprimir resultados finales antes de conservar la evidencia local completa.

No se invoca `fit`, `train`, `choose_threshold` ni `write_package`. Los tests instalarán
centinelas que fallen si se llaman, incluidos los métodos de ajuste del preprocesador.

### 3. Diferencia definida una sola vez

La comparación usa los mismos pacientes de train originales, modelo y umbral del test.
Para cada medida `m`: `gap[m] = train[m] - test[m]`; se avisa si `abs(gap[m]) > 0.05`.
En recall/precisión/F1, `100 * gap` se comunica como puntos porcentuales; en AUC se informa
la diferencia de AUC (0,05), no un porcentaje de pacientes. Se conservan valores sin redondear
y se prueban exactamente 0,05 y sus vecinos; no se usa el texto redondeado para decidir.
La comparación se hará con aritmética decimal a partir de la representación completa de las
métricas, sin redondearlas: evita que restar 0,90 y 0,85 en binario produzca una falsa alarma.
Ejemplo ilustrativo: recall train 0,90 y test 0,84 implica 6 puntos menos en test y alarma.
Es una señal descriptiva, no prueba de sobreajuste ni autorización para corregir mirando test.
Política elegida por David y confirmada por Caro en `8ab75fd`; falta autorización específica
para la ejecución real.

### 4. Reserva única y recuperación proporcionadas al proyecto

Registro local designado en `.final-evaluation/` (se añadirá a `.gitignore`), compartido por
los procesos del operador que realiza la única evaluación. Clave: hash de CSV y hash de
índices, sin nombre del modelo, para impedir volver a probar con otra candidata. Creación
exclusiva de un directorio por clave; no usar «si no existe, crearlo» como bloqueo.

Estados: `reserved`, `aggregated`, `publishing`, `finished` o `uncertain`. No se borra una
reserva para reintentar. Fallo después de reservar sin agregados válidos significa revisión
humana; no hay `--force` ni liberación automática. Las actualizaciones de recibo/resultado
usan temporal en el mismo directorio y reemplazo atómico; UTF-8 y LF explícitos.

Primero se guardan agregados. Al publicar se crea una sola ejecución en el experimento
`ictus-final-test`, y su `run_id` se guarda antes de enviar métricas/artefactos. Reintentar
publicación usa ese mismo ID, compara lo ya enviado y completa lo que falta sin recalcular.
Una caída entre crear la ejecución y conservar su ID deja incertidumbre: se concilia con
MLflow manualmente antes de continuar. No se crea otra ejecución por defecto.

Esto protege solo el registro designado en un sistema de archivos local compatible;
no es una transacción distribuida ni un bloqueo global entre ordenadores. El equipo debe
acordar un único operador, registro y almacén antes del test real. No se promete que cambiar
de carpeta, borrar el registro o ejecutar otro programa no permita repetir la consulta.

### 5. Evidencia final y fuentes de verdad

Resultado agregado `result.json`: esquema, decisión/ficha y sus commits/huellas, versión y
huellas de piezas, revisión del evaluador, identidad de partición, librerías, cantidades,
`train`, `test`, `gap`, `alarms` y matriz de test. Sin filas ni predicciones individuales.
La matriz incluye etiquetas claras: filas reales y columnas predichas, 0 sin antecedentes
de ictus y 1 con antecedentes. Es dato agregado para #45, no la redacción de ese informe.

MLflow final registra `recall`, `precision`, `f1`, `roc_auc`, `threshold` como test,
`train_<m>` y `gap_<m>` para las cuatro medidas; etiquetas `evaluation_group=test`,
`author`, `model`, `package_version`, `source_run_id` y huellas/commits como parámetros.
`result.json` es el artefacto íntegro; no se sobrescribe `config.json` con métricas de test.
Un recibo separado conserva estado y `run_id`, evitando referencias circulares en hashes.
Una exportación pública de los mismos agregados puede usarse en #45 previa revisión;
no se modifica `reports/experimentos.csv` ni el exportador de validación.

## Risks / Trade-offs

- Revelar test es irreversible → ensayo completo sintético, revisión y permiso específicos
  antes de la ejecución real; un fallo no restaura la independencia del test.
- Un bloqueo local no cubre todos los equipos → operador/registro únicos coordinados,
  sin describir la protección como garantía universal ni automatizar consultas por PR.
- #30 puede entregar otra candidata → ficha y ruta como entrada; no codificar nombre, tipo,
  umbral, estrategia de IMC o ruta personal de un modelo concreto.
- Cambios del paquete durante la evaluación → usar copia verificada de procedencia conocida,
  mantenerla sin escritores y contrastar huellas antes/después; discrepancia deja intento
  incierto, no habilita repetición automática. Se documenta esta limitación operacional.
- Alarma por varias métricas no es inferencia estadística → informar magnitud/dirección,
  no etiquetar utilidad clínica ni buscar otra versión por su resultado en test.
- Logs/excepciones de librerías pueden filtrar información → mensajes sanitizados,
  agregados únicamente y pruebas con identificadores/predictores sintéticos centinela.

## Migration Plan

1. Revisar esta propuesta, incluida la alarma; implementar solo preparación y ensayos sintéticos
   en una solicitud posterior. No hay migración de datos ni modelos ni servicio nuevo.
2. Caro termina #30/#31. Acordar qué paquete exacto se entrega y verificar procedencia,
   entorno, operador, registro/almacén, ficha registrada y revisión de Caro antes del test.
3. Pedir autorización informada para la evaluación real y sus escrituras concretas. Esta fase
   no se ejecuta como parte de «implementar #32» sin esa autorización separada.
4. Tras la evaluación, conservar evidencia; fallos de registro se recuperan sin inferir.
   Antes de consumir test se puede abandonar el plan sin revelarlo; después no existe rollback
   que permita afirmar que el test vuelve a estar reservado e independiente.

## Verification

Revisión documental de esta preparación (no ejecuta el evaluador):

1. Usar `feat/32-final-test-evaluation`, creada desde `343d950`, y comprobar
   `git status --short --branch`. Solo lee el estado; no cambiar de rama descartando trabajo.
2. Leer `proposal.md`, esta guía, `specs/final-model-evaluation/spec.md` y `tasks.md` en
   este directorio. Esperado: ninguna candidata/umbral final prefijados, tareas sintéticas
   separadas de la evaluación real y compatibilidad con las funciones de #27 ya integradas.
3. Ejecutar `npx -y @fission-ai/openspec@2.3.0 validate evaluate-final-model-once --strict
   --no-interactive` como un solo comando. Esperado: cambio válido. Puede descargar la
   herramienta en caché si falta; no abre CSV, entrena ni escribe MLflow o GitHub.
4. Ejecutar `task docs:check`. Esperado: presupuestos y enlaces correctos; su comprobación
   de enlaces excluye `openspec/`, por lo que los enlaces de esta propuesta se revisan aparte.
5. Si falla o Caro discrepa del relevo/alarma, corregir el plan y repetir estos controles
   antes de implementar. Una validación documental correcta no prueba código inexistente
   ni constituye permiso para consultar test, publicar, aprobar o integrar.
