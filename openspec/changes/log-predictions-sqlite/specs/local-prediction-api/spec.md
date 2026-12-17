## MODIFIED Requirements

### Requirement: Inferencia sin aprendizaje ni persistencia de pacientes

Las consultas SHALL reutilizar el ajuste del paquete sin cambiar medianas, escalas,
categorías ni umbral. SHALL NOT abrir datasets, evaluar el test ni entrenar. SHALL NOT
almacenar cuerpos o predicciones en archivos, SQLite o registros, salvo en el registro de
auditoría SQLite configurado mediante `PREDICTIONS_DB`. Los sustitutos de prueba SHALL
permanecer aislados de la configuración del servidor de producción.

#### Scenario: Repetición con paciente sintético
- **WHEN** se repite una consulta contra el paquete ya cargado sin `PREDICTIONS_DB`
- **THEN** se conserva el ajuste y no se crean registros de pacientes ni artefactos de evaluación

#### Scenario: Modelo real no disponible durante la demo
- **WHEN** el servidor no logra cargar su paquete configurado
- **THEN** devuelve 503 y nunca conmuta a los sustitutos usados en las pruebas

## ADDED Requirements

### Requirement: Registro de auditoría de predicciones en SQLite

Con `PREDICTIONS_DB` configurada, cada respuesta 200 de `/predict` SHALL guardar una fila en
la tabla `predictions` con la entrada validada, clase, probabilidad, versión del paquete,
umbral, origen `api` y fecha UTC. Si la fila no se puede guardar, SHALL responder 500 sin
predicción. Las respuestas 422 y 503 SHALL NOT guardarse.

#### Scenario: Predicción servida y auditada
- **WHEN** un paciente sintético válido recibe 200 con el registro activo
- **THEN** la tabla tiene una fila nueva con su entrada y la misma clase y probabilidad

#### Scenario: Registro no disponible
- **WHEN** la fila no se puede escribir
- **THEN** la API responde 500 `internal_error` y no devuelve probabilidad

#### Scenario: Entrada inválida o modelo ausente
- **WHEN** la petición recibe 422 o 503
- **THEN** no se crea ninguna fila

### Requirement: Base local y solo pacientes sintéticos

`task api` SHALL usar `data/predictions.db`, ignorado por Git. Pruebas y demo SHALL usar solo
pacientes sintéticos; `task api:seed` SHALL generarlos con semilla fija y origen `synthetic`.

#### Scenario: Carga de la demo
- **WHEN** se ejecuta `task api:seed` dos veces con la misma semilla
- **THEN** se guardan los mismos pacientes inventados, marcados como `synthetic`

#### Scenario: Fichero fuera de Git
- **WHEN** se comprueba `data/predictions.db` con `git check-ignore`
- **THEN** está ignorado
