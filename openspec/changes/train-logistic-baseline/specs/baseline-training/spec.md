# Spec Delta

## Purpose

Dar un listón reproducible contra el que juzgar la red neuronal, con el desbalance tratado,
las cinco métricas fijas medidas en validación y el grupo de test intacto.

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## ADDED Requirements

### Requirement: Ajuste exclusivo con el grupo de entrenamiento

El sistema SHALL ajustar preprocesado y clasificador únicamente con las filas del grupo
`train` del manifiesto compartido. SHALL leer el grupo `validation` solo para evaluar, nunca
para ajustar. SHALL NOT leer, transformar, contar ni resumir las filas del grupo `test`.
SHALL validar la identidad del CSV frente al manifiesto antes de entrenar y SHALL fallar sin
entrenar si no corresponde.

#### Scenario: Las filas reservadas no influyen en el resultado
- **WHEN** se alteran los valores de las filas del grupo `test` y se repite la ejecución
- **THEN** las cinco métricas son idénticas a las de la ejecución anterior

#### Scenario: CSV que no corresponde al manifiesto
- **WHEN** el CSV tiene un `sha256` distinto del registrado en el manifiesto
- **THEN** se rechaza con un error de identidad y no se ajusta ningún modelo

### Requirement: Clasificador lineal con el desbalance tratado

El sistema SHALL ofrecer una regresión logística con `class_weight="balanced"` por omisión,
semilla fija y `max_iter` suficiente, como estimador clonable sin ajustar. SHALL exponer el
tratamiento del desbalance y la estrategia de imputación como argumentos con valor por
omisión, no como constantes internas. SHALL convertir en error la falta de convergencia, en
lugar de devolver métricas de un ajuste incompleto.

#### Scenario: El tratamiento del desbalance tiene efecto medible
- **WHEN** se ajustan el mismo clasificador con `class_weight="balanced"` y sin él sobre un
  conjunto sintético desbalanceado
- **THEN** la versión equilibrada obtiene mayor recall de la clase positiva

#### Scenario: Ajuste sin convergencia
- **WHEN** se ajusta con un número de iteraciones insuficiente
- **THEN** se rechaza con un error de convergencia y no se devuelven métricas

### Requirement: Cinco métricas fijas con nombres estables

El sistema SHALL devolver exactamente `recall`, `precision`, `f1`, `roc_auc` y `threshold`,
con esos nombres, como resultado de evaluar un modelo ajustado sobre un grupo. SHALL calcular
`roc_auc` con las probabilidades y las tres primeras con las predicciones del umbral vigente.
SHALL devolver `precision` igual a 0 cuando no haya ningún positivo predicho, sin excepción
ni valor ausente. SHALL NOT añadir, renombrar ni omitir métricas según el modelo evaluado.

#### Scenario: Separación perfecta
- **WHEN** se evalúa un modelo que ordena correctamente todas las probabilidades
- **THEN** `recall`, `precision`, `f1` y `roc_auc` valen 1.0

#### Scenario: Ningún positivo predicho
- **WHEN** todas las probabilidades quedan por debajo del umbral
- **THEN** `precision` vale 0, `recall` vale 0 y la evaluación no falla

### Requirement: Umbral declarado y parte de la salida

El sistema SHALL aplicar un umbral declarado, con 0.5 por omisión, y SHALL incluirlo en cada
resultado aunque nadie lo haya ajustado. SHALL predecir la clase positiva cuando la
probabilidad sea igual al umbral. SHALL NOT elegir el umbral mirando ningún grupo de datos.

#### Scenario: Probabilidad exactamente igual al umbral
- **WHEN** la probabilidad estimada de un paciente coincide con el umbral
- **THEN** se predice la clase positiva

### Requirement: Ejecución reproducible y sin efectos colaterales

El sistema SHALL producir métricas idénticas en ejecuciones sucesivas con los mismos datos y
la misma semilla. SHALL ofrecer un comando que imprima las cinco métricas con el número de
filas de entrenamiento y validación. SHALL NOT escribir artefactos, registrar ejecuciones en
MLflow, descargar archivos ni modificar el manifiesto.

#### Scenario: Dos ejecuciones seguidas
- **WHEN** se ejecuta el baseline dos veces sobre el mismo CSV y manifiesto
- **THEN** las cinco métricas coinciden y no aparecen archivos nuevos en el repositorio
