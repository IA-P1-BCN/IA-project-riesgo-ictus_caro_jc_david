# experiment-tracking Specification

## Purpose

Registrar cada entrenamiento en MLflow con las mismas métricas y su paquete, y exportar las
ejecuciones a un fichero versionable que sirva de evidencia compartida.

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Requirements

### Requirement: Una ejecución de MLflow por entrenamiento

El sistema SHALL registrar cada entrenamiento como una ejecución del experimento `ictus`, con
nombre `<modelo>-<qué cambia>`, etiquetas `author` y `model`, los parámetros del modelo, la
semilla y la identidad de la partición (hash del CSV y hash de los índices).

#### Scenario: Ejecución auditable
- **WHEN** se entrena un modelo con `task model:train`
- **THEN** la ejecución guarda nombre, autor, tipo de modelo, parámetros, semilla y los hashes
  de la partición

### Requirement: Mismas cinco métricas, en validación

El sistema SHALL registrar exactamente `recall`, `precision`, `f1`, `roc_auc` y `threshold`,
medidas en validación con el umbral que elige la regla de #17. SHALL NOT leer el grupo de test.

#### Scenario: Métricas comparables entre ejecuciones
- **WHEN** se comparan dos ejecuciones de modelos distintos
- **THEN** ambas tienen las mismas cinco métricas, sobre el mismo grupo de validación

### Requirement: Paquete del modelo como artefacto

El sistema SHALL escribir el paquete de `model-package` en una versión nueva y SHALL
registrarlo como artefacto de la ejecución, con su versión en la etiqueta `package_version`.
El umbral del paquete SHALL ser el registrado como métrica, con su procedencia de validación.

#### Scenario: Del registro al paquete
- **WHEN** se abre una ejecución en MLflow
- **THEN** su artefacto `package/` carga con `load_package` y aplica el umbral registrado

### Requirement: Evidencia exportable sin pacientes

El sistema SHALL exportar las ejecuciones terminadas a un CSV con nombre, autor, modelo,
parámetros que cambian y las cinco métricas, con finales de línea LF y sin datos de pacientes
ni rutas locales.

#### Scenario: Evidencia en Git
- **WHEN** se ejecuta `task mlflow:export`
- **THEN** `reports/experimentos.csv` tiene una fila por ejecución terminada, ordenadas por nombre
