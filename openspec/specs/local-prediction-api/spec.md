# local-prediction-api Specification

## Purpose

Ofrecer una API HTTP local que valida los datos de un paciente sintético y consulta un
paquete entrenado, sin duplicar aprendizaje ni exponer datos de salud en errores o registros.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Requirements

### Requirement: Servicio local con dos rutas

El servicio SHALL ofrecer `GET /health` y `POST /predict`, escuchando por omisión en
`127.0.0.1:8000`. Las pruebas y demo SHALL usar pacientes inventados. SHALL NOT presentar
la clasificación como diagnóstico clínico ni como predicción validada de riesgo futuro.

#### Scenario: Arranque local
- **WHEN** se ejecuta el comando documentado con su configuración predeterminada
- **THEN** el servidor escucha solo en la interfaz local y no se despliega públicamente

### Requirement: Vida del proceso distinta de disponibilidad del paquete

`GET /health` SHALL responder 200 con `{"status":"ok"}` cuando el proceso HTTP responde,
sin inferencia ni acceso a CSV. Esa respuesta SHALL indicar vida del proceso, no que exista
un modelo disponible ni que su rendimiento esté acreditado.

#### Scenario: Proceso vivo sin modelo
- **WHEN** no se ha podido disponer de un paquete y el servidor está atendiendo
- **THEN** `/health` responde 200 y una entrada válida de `/predict` responde 503

### Requirement: Un objeto con los diez predictores originales

`POST /predict` SHALL exigir un único objeto JSON con `age`, `avg_glucose_level`, `bmi`,
`hypertension`, `heart_disease`, `gender`, `ever_married`, `work_type`, `Residence_type` y
`smoking_status`. SHALL rechazar listas, campos adicionales y campos ausentes. `bmi` SHALL
ser requerido aunque admita `null`.

#### Scenario: IMC desconocido explícito
- **WHEN** llegan los diez campos y `bmi` es `null`
- **THEN** la entrada conserva la ausencia para que la resuelva el preprocesado ajustado

#### Scenario: IMC omitido o resultado real enviado
- **WHEN** falta `bmi` o se envían `id`, `stroke` u otros campos adicionales
- **THEN** la respuesta es 422 y no se consulta al predictor

### Requirement: Tipos y dominios sin conversiones silenciosas

La entrada SHALL exigir números JSON finitos, sin convertir textos o booleanos; edad no
negativa, glucosa e IMC positivos, y banderas numéricas 0/1. Solo `bmi` admite `null`.
SHALL conservar y validar las categorías de `patient-preprocessing`, sin equivalencias
inventadas ni catálogos aprendidos de peticiones.

#### Scenario: Tipos o dominios inválidos
- **WHEN** edad es `"40"`, una bandera es `true`, glucosa vale cero o una categoría es inválida
- **THEN** la respuesta es 422 sin inferencia ni corrección silenciosa

#### Scenario: Categorías válidas poco frecuentes
- **WHEN** una petición válida utiliza `Other`, `Unknown`, `children` o `Never_worked`
- **THEN** se conserva la etiqueta y no se descarta al paciente

#### Scenario: Valor no finito frente a ausencia
- **WHEN** el cuerpo contiene `NaN` o infinitos en lugar de un número finito o de `null`
- **THEN** se rechaza con 422, sin tratarlo como un IMC ausente válido

### Requirement: Umbral y selección de paquete fuera de la petición

El cliente HTTP SHALL NOT poder elegir el umbral, ruta, versión o tipo del paquete.
Esos campos en el cuerpo SHALL rechazarse con 422 como campos adicionales. El servicio
SHALL usar exclusivamente el umbral del paquete cargado, incluida la igualdad como positiva.

#### Scenario: Intento de cambiar el umbral
- **WHEN** el cliente añade `threshold` a los datos del paciente
- **THEN** recibe 422 y no cambia la clasificación del paquete ni se invoca inferencia

### Requirement: Un paquete confiable cargado al arrancar

La ruta del paquete SHALL proceder de la configuración del proceso. El servicio SHALL
intentar cargarlo una sola vez por proceso al arrancar, comprobando la compatibilidad
definida en `model-package`. SHALL NOT buscar automáticamente el más reciente, descargar,
reentrenar ni volver a cargar el paquete por petición.

#### Scenario: Varias peticiones
- **WHEN** llegan dos peticiones válidas al mismo proceso con paquete disponible
- **THEN** se consulta el mismo paquete cargado sin releer sus archivos

#### Scenario: Ruta ausente o paquete incompatible
- **WHEN** no hay ruta configurada o el paquete no supera la carga
- **THEN** el proceso permanece vivo sin modelo utilizable y no fabrica un sustituto

### Requirement: Consulta independiente de la librería del modelo

La API SHALL entregar los diez predictores a la inferencia de `model-package`; ese paquete
SHALL producir sus 22 columnas internas con el preprocesado ya ajustado. La capa HTTP
SHALL NOT preparar otra matriz, aplicar otro umbral ni despachar por tipo de clasificador.

#### Scenario: Cambio entre paquetes compatibles
- **WHEN** se usa un paquete propio de scikit-learn o de Keras con la misma interfaz
- **THEN** se mantiene el contrato HTTP sin duplicar preprocesado o cálculo de probabilidades

### Requirement: Respuesta de un solo paciente con procedencia

Una consulta correcta SHALL responder 200 con exactamente `class` (entero 0/1),
`probability` (probabilidad finita de `stroke=1` entre 0 y 1), `version` (texto), `threshold`
(número), `threshold_provenance` (objeto), `warnings` y `patient_warnings` (listas de textos).
Los valores SHALL proceder de la consulta del paquete, no de constantes de la API.

#### Scenario: Consulta correcta
- **WHEN** la inferencia devuelve una predicción válida para el único paciente
- **THEN** se transmite su clase y probabilidad, junto a la versión, umbral y procedencia aplicados

#### Scenario: Probabilidad igual al umbral
- **WHEN** el paquete calcula una probabilidad exactamente igual a su umbral
- **THEN** la clase comunicada es 1, con ese mismo umbral, sin comparación alternativa en HTTP

### Requirement: Avisos de consulta y paciente separados

La respuesta SHALL mantener en `warnings` los avisos generales de la consulta y en
`patient_warnings` los que pertenecen al paciente. SHALL conservar el aviso de IMC estimado
producido por el paquete y SHALL NOT atribuir un aviso general a un paciente concreto.

#### Scenario: IMC ausente
- **WHEN** el paquete informa que ha imputado el IMC del paciente consultado
- **THEN** ese aviso llega en `patient_warnings`, separado de los avisos de cobertura en `warnings`

### Requirement: Error de entrada seguro y anterior a la disponibilidad

Una entrada inválida SHALL responder 422 con `error.code="invalid_request"`, un `message`
seguro y `fields`, lista de nombres del contrato o `$` para el cuerpo. SHALL validar la
entrada antes de comprobar disponibilidad. SHALL NOT incluir valores recibidos, claves
desconocidas, cuerpo, `input`, contextos de excepciones o filas de pacientes.

#### Scenario: JSON mal formado o raíz inválida
- **WHEN** el cuerpo está mal formado o su raíz es una lista
- **THEN** devuelve 422 con `fields=["$"]`, sin copiar fragmentos originales

#### Scenario: Entrada inválida y modelo ausente
- **WHEN** faltan campos requeridos y el modelo no está disponible
- **THEN** devuelve 422, no 503, y no llama al predictor

#### Scenario: Clave adicional que contiene un dato privado
- **WHEN** el cuerpo incluye un nombre de campo desconocido con un marcador privado
- **THEN** el error usa `$` para esa parte sin reproducir el nombre ni su valor

### Requirement: Ausencia de modelo sin predicción de respaldo

Una petición válida sin paquete utilizable SHALL recibir 503 con
`error.code="model_unavailable"`, `message` seguro y `fields=[]`, sin clase ni probabilidad.
SHALL NOT activar un predictor de prueba, entrenar o descargar un artefacto para responder.

#### Scenario: Dependencia ausente
- **WHEN** se consulta con datos válidos y no hay modelo utilizable
- **THEN** se recibe 503 sin valores predictivos inventados

### Requirement: Fallo interno sin filtración de información

Una excepción de inferencia o salida incompatible SHALL producir 500 con
`error.code="internal_error"`, `message` seguro y `fields=[]`. Respuesta y registros SHALL
excluir cuerpo recibido, predictores, identificadores, trazas, rutas y detalles de excepciones.
SHALL NOT convertir el fallo en una clasificación por defecto.

#### Scenario: Excepción con datos sensibles
- **WHEN** una dependencia falla con un mensaje que contiene un marcador privado
- **THEN** el cliente recibe un error genérico y ni respuesta ni logs contienen el marcador

#### Scenario: Salida del predictor incompatible
- **WHEN** el predictor devuelve varias predicciones, probabilidad no finita o estructura inválida
- **THEN** se devuelve 500 sin una respuesta predictiva parcial

### Requirement: Inferencia sin aprendizaje ni persistencia de pacientes

Las consultas SHALL reutilizar el ajuste del paquete sin cambiar medianas, escalas,
categorías ni umbral. SHALL NOT abrir datasets, evaluar el test, entrenar ni almacenar
cuerpos o predicciones en archivos, SQLite o registros. Los sustitutos de prueba SHALL
permanecer aislados de la configuración del servidor de producción.

#### Scenario: Repetición con paciente sintético
- **WHEN** se repite una consulta contra el paquete ya cargado
- **THEN** se conserva el ajuste y no se crean registros de pacientes ni artefactos de evaluación

#### Scenario: Modelo real no disponible durante la demo
- **WHEN** el servidor no logra cargar su paquete configurado
- **THEN** devuelve 503 y nunca conmuta a los sustitutos usados en las pruebas
