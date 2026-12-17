# Design

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Context

Motivación y límites de entrega en `proposal.md`. Base inicial `origin/main` `544b785`;
pull autorizado antes de continuar hasta `5b3aa25`, con Render, SQLite y formulario integrados.
No cambian partición, inferencia ni dependencias. #32 está cerrada; #46 tiene datos y paquete disponibles,
pero no hay todavía código de importancia ni gráfico. Solo se ha comprobado la existencia
del CSV local: no se ha abierto ni calculado una métrica nueva.

Fuentes ejecutables inspeccionadas:

- `src.split.load_split`: verifica CSV, esquema del manifiesto e índices sin regenerarlos.
- `src.model_package.partition_identity`, `load_package` y `predict`: identidad compartida,
  carga y consulta; el paquete conserva preprocesado, 22 entradas internas y umbral.
- `src.preprocess.FEATURES`: orden de los diez predictores originales.
- `src.baseline.compute_metrics`: cálculo existente de AUC y métricas; no repetir su fórmula.
- `src.baseline.load_groups`: devuelve entrenamiento/validación, pero hace otra lectura CSV.
- `src.final_evaluation._load_final_groups`: usa una instantánea binaria comprobada, pero
  selecciona entrenamiento/test. No se invocará este lector privado para explicar validación.

## Goals / Non-Goals

**Goals:** un módulo pequeño y comprobable, resultados agregados reproducibles y útiles para
#46/#49, con verificación de identidad, incertidumbre honesta y compatibilidad Windows.

**Non-Goals:** reorganizar lectores o evaluadores anteriores, modificar contratos publicados,
introducir SHAP/servicios nuevos, comparar otro modelo o volver a seleccionar variables/umbral.

## Decisions

### 1. Validación, no test ni datos de entrenamiento

La función de carga de `src/importance.py` llamará a `load_split` y comparará
`partition_identity(manifest)` con `package.config['partition']`. Tomará una instantánea
binaria del CSV y verificará que su SHA256 coincide con el manifiesto **antes** de construir
el DataFrame desde esos mismos bytes. Seleccionará solo los índices ordenados de validación,
los predictores de `FEATURES` y su categoría real. La conversión numérica no aprenderá nada:
usará las columnas continuas/binarias del módulo de preprocesado y errores sin valores privados.

Se evita usar `load_groups` porque su segunda lectura no acredita por sí sola la identidad
de los bytes analizados; no se cambia ese módulo incidentalmente. La selección local de
validación no sustituye las reglas de `load_split`. No se ofrece selector de grupo test/train.

**Acceso real:** la validación del manifiesto lee el CSV completo y sus etiquetas; no es una
barrera física que impida leer filas de test. Solo validación puede llegar a inferencia,
métricas y permutaciones. Esta distinción se explicará antes de solicitar el cálculo real.

### 2. Pérdida de AUC sobre los predictores originales

Por omisión: cinco repeticiones, semilla `src.split.SEED` (42). Un generador de numpy recorre
`FEATURES` en su orden publicado. Cada repetición parte de una copia independiente del lote
original y permuta una sola columna, incluidos los nulos de IMC. Así las categorías codificadas
y el indicador de IMC ausente se regeneran coherentemente dentro del paquete.

`predict(package, X)` proporciona probabilidades y `compute_metrics(..., threshold=package.threshold)`
da el AUC. Se conserva solo ese AUC para el análisis. No hay un adaptador que vuelva a despachar
Keras/scikit-learn ni otra transformación. Por repetición: `AUC_original - AUC_permutada`;
por predictor: media y desviación estándar con `ddof=0`. Se conservan las diez entradas y signos.

Se elige AUC en vez de recall para estudiar la ordenación sin que un pequeño movimiento junto
al umbral domine el gráfico. No cambia la métrica principal del proyecto ni su selección previa.
No se ejecuta `sklearn.inspection.permutation_importance` sobre las 22 columnas preparadas:
rompería la unidad del predictor y exigiría otro contrato de entrada.

### 3. Cálculo separado de lectura, escritura y presentación

El núcleo recibirá un paquete ya cargado y el lote de validación; no abre CSV, ajusta ni escribe.
El orquestador carga el paquete confiable una vez, verifica identidad y destinos, ejecuta el
núcleo, construye los agregados y finalmente publica los artefactos. Las funciones comunes
conservan la autoridad de validación e inferencia; el nuevo módulo solo coordina el análisis.

Pruebas de núcleo: dependencia controlada de inferencia, sintéticos con señal conocida y
predictor constante; no usar el dataset real para ajustar las pruebas. Pruebas de integración:
paquetes propios scikit-learn/Keras de fixtures, máscaras de validación y prohibiciones sobre
`fit`, escritura de paquetes, MLflow y elección de umbral. Comprobar pesos, preprocesador,
entradas y bytes antes/después.

### 4. Evidencia pequeña, privada y trazable

Destinos propuestos: `reports/importance_validation.json` y
`reports/figures/importance_validation.svg`. Ambos nuevos; si existe cualquiera, se rechaza
antes de calcular y se solicita otra ruta. No habrá `--force` ni sobrescritura silenciosa.
Los datos se calculan/validan antes de escribir; no se promete transacción distribuida entre
dos archivos. Un fallo de escritura no se considerará entrega verificada.

JSON: versión de esquema, grupo `validation`, métrica, AUC original, tamaño/positivos,
configuración de permutación, diez medias/desviaciones y diferencias de cada repetición;
SHA256 de CSV, manifiesto, piezas del paquete, fuente del módulo y lockfile; identidad de
partición, versión/umbral del paquete, revisión Git y versiones de librerías. No guardar
rutas absolutas, pacientes ni probabilidades individuales. Las listas de diferencias son
agregados por predictor, no filas del dataset.

Gráfico horizontal con las diez variables, línea de cero, media y barras de desviación;
identificar validación y unidades de AUC. La desviación describe las permutaciones, **no**
un intervalo de confianza sobre pacientes ni una prueba de significación. Empates: orden
estable según `FEATURES`. Negativos permanecen visibles. SVG sin fecha volátil si el backend
lo permite; no introducir dependencias para ello.

### 5. Integración mínima y comandos

CLI en `src/importance.py`, tarea `model:importance` con `desc`/`summary`. Valores por omisión
de CSV/manifiesto importados de `src.split`; paquete desde ruta explícita o `MODEL_PACKAGE_DIR`,
nunca el más reciente. Rutas de salida propias con rechazo de existentes. Mensajes imprimibles
en cp1252; texto UTF-8 y LF; rutas con pathlib. La guía diferenciará lecturas y escrituras.

Actualizar `docs/informe.md` solo con tres conclusiones observadas y enlace al JSON/figura,
manteniendo las tablas de #32 intactas. En README solo añadir enlace a la guía desde la fila
de modelado existente, con revisión de Juan Carlos; no tocar cifras o estado de su issue #47.
La presentación #49 fue cerrada por el equipo como no realizable durante esta implementación;
no se crea ni se asume como entrega pendiente. Este resultado queda disponible para el informe.

## Risks / Trade-offs

- Validación ya participó en selección → identificar el análisis como exploratorio, no como
  nueva evaluación independiente ni evidencia operativa.
- Correlaciones y combinaciones irreales tras permutar → explicar que una importancia baja
  no demuestra irrelevancia clínica, y una alta no demuestra causalidad.
- Cinco repeticiones tienen resolución limitada → publicar variación, signos y configuración;
  no escoger semilla/repeticiones después para hacer más atractivo el ranking.
- Lectura completa del CSV para identidad → advertir alcance, calcular exclusivamente sobre
  validación y probar qué filas alcanzan el predictor con datos sintéticos identificables.
- Cambios del archivo entre lecturas → comprobar la instantánea que realmente se parsea.
- Cargar pickle/keras ajenos → aceptar solo el paquete propio verificado y versiones compatibles;
  el análisis no repara incompatibilidades reentrenando.
- Salidas existentes o permisos insuficientes → comprobar antes el destino y reproducir fallos
  en temporales propios; no cambiar permisos de producción ni aceptar cualquier excepción.

## Migration Plan

Solo adición local: primero propuesta, después aplicación explícita y tests sintéticos. Antes
del cálculo real se confirmará el alcance de acceso a validación. Se conservarán paquete,
manifiesto y evaluación original. No hay migración de base de datos ni despliegue. Cualquier
publicación deberá verificar el commit exacto y los checks remotos; CP no autoriza merge.

## Review Refinements

En la revisión de `4ac0da5`, Caro reproduce Windows y propone diagnóstico y avisos más útiles.
Se añade `--debug` solo como opción explícita: muestra tipos de excepción y módulo/función/línea
del código propio, sin imprimir `str(error)`, líneas de código, locales o rutas. No habrá
variable DEBUG que lo active de forma implícita. Las trazas completas se descartan porque
pueden revelar valores de predictores o rutas en el mensaje de una excepción.

La diferencia de commit se reconocerá únicamente cuando el aviso coincida con el que genera
`src.model_package.load_package` para los commits del paquete y código. Otros avisos seguirán
contados sin imprimir sus mensajes. El JSON futuro añadirá un resumen de categorías conservando
`load_warning_count`; no se reescriben los artefactos publicados ni se repite validación por un
cambio de diagnóstico. Sus huellas siguen identificando el código original de aquella ejecución.
