# final-model-evaluation Specification

## Purpose

Medir una sola vez el paquete final previamente seleccionado y conservar sus métricas,
su comparación train/test y su procedencia sin volver a entrenar ni reutilizar el test.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Requirements

### Requirement: Selección previa y autorización explícita

El sistema SHALL exigir una decisión de selección registrada en Git antes de evaluar test,
que identifique el paquete original y la regla de #31. SHALL exigir confirmación explícita
de la ejecución final. Una preparación o consulta de estado SHALL NOT evaluar ni resumir
el test, registrar métricas finales ni consumir la reserva.

#### Scenario: Selección pendiente
- **WHEN** falta la decisión registrada o la confirmación de ejecución final
- **THEN** no se obtienen predicciones de test ni se crea una ejecución final de MLflow

### Requirement: Paquete y partición exactos

El sistema SHALL comprobar la identidad de las piezas del paquete seleccionado, el CSV y
los índices/configuración del manifiesto compartido. SHALL rechazar discrepancias sin
regenerar la partición, reentrenar ni sustituir el paquete por otro disponible.

#### Scenario: Cambia una pieza del paquete
- **WHEN** el modelo, preprocesado o configuración difiere de lo identificado al seleccionar
- **THEN** la ejecución falla antes de evaluar el test

#### Scenario: Otro reparto con el mismo CSV
- **WHEN** el CSV coincide pero los índices no son los usados por el paquete seleccionado
- **THEN** se rechaza la evaluación sin modificar el manifiesto

### Requirement: Inferencia sin ajuste sobre train y test

El sistema SHALL evaluar el mismo paquete cargado sobre train y test originales, sin
sobremuestreo, ajuste, selección de umbral ni cambios del preprocesado. SHALL aplicar el
umbral del paquete a ambos grupos. Las probabilidades SHALL proceder de la misma vía de
inferencia que consume la API. Validación SHALL NOT incorporarse al entrenamiento.

#### Scenario: Umbral ya elegido
- **WHEN** se evalúan train y test con un paquete de umbral distinto de 0,5
- **THEN** ambos usan exactamente ese umbral sin invocar entrenamiento ni búsqueda

### Requirement: Métricas y agregados reutilizables

El sistema SHALL conservar recall, precisión, F1 y AUC-ROC para train y test, con el umbral
aplicado y número de pacientes/positivos de cada grupo. SHALL conservar la matriz de
confusión de test, con categorías reales por filas y predichas por columnas, orden 0, 1.
SHALL NOT persistir predicciones, probabilidades, etiquetas ni registros individuales.

#### Scenario: Informe posterior
- **WHEN** se prepara el informe #45 a partir de la evidencia final
- **THEN** puede obtener métricas y matriz agregada sin volver a ejecutar inferencia en test

### Requirement: Diferencias y alarma fijadas antes de consultar el test

El sistema SHALL registrar train menos test para recall, precisión, F1 y AUC-ROC y avisar
por cada diferencia absoluta mayor que 0,05, sin redondear antes de comparar. SHALL
distinguir valor firmado, magnitud y dirección. El umbral SHALL NOT compararse como una
métrica de rendimiento. La alarma SHALL NOT iniciar ajustes ni sustituir el modelo.

#### Scenario: Frontera de cinco puntos
- **WHEN** la diferencia absoluta es exactamente 0,05 o supera ese valor
- **THEN** solo el segundo caso activa la alarma; se conservan ambos valores sin ocultarlos

#### Scenario: Test supera a train
- **WHEN** una métrica de test supera en más de 0,05 la de train
- **THEN** también se avisa, indicando que test es mayor, sin describirlo como caída

### Requirement: Una sola reserva consumida por partición

El sistema SHALL reservar de forma exclusiva la evaluación antes de inferir sobre test y
rechazar otro intento para el mismo CSV e índices en el registro designado, aunque cambie
el paquete o nombre de ejecución. SHALL conservar intentos incompletos sin liberarlos
automáticamente. La garantía SHALL declararse limitada al registro compartido utilizado.

#### Scenario: Dos procesos compiten
- **WHEN** dos procesos intentan evaluar la misma reserva usando el mismo registro
- **THEN** solo uno accede a inferencia de test y el otro falla sin evaluar

#### Scenario: Se cambia de modelo después
- **WHEN** se solicita evaluar otro paquete sobre una reserva ya consumida
- **THEN** se rechaza sin volver a inferir ni borrar la evidencia anterior

### Requirement: Ejecución final diferenciada de los experimentos de validación

El sistema SHALL asociar la evaluación final a una sola ejecución de MLflow, separada del
experimento que exporta resultados de validación. SHALL registrar versión y hashes del
paquete, decisión previa, identidad de partición, revisión del evaluador y agregados.
SHALL NOT modificar las métricas de validación almacenadas en el paquete original.

#### Scenario: Exportación de experimentos de entrenamiento
- **WHEN** se exporta la tabla de experimentos de validación después de la evaluación final
- **THEN** no incorpora resultados de test como si fueran resultados de validación

### Requirement: Recuperación sin repetir inferencia

El sistema SHALL conservar los agregados antes de publicarlos y reutilizar el mismo
identificador de ejecución ante fallos de registro. SHALL NOT recalcular predicciones para
reintentar publicar. Si no puede determinar si el test ya se consultó o si se creó una
ejecución, SHALL detenerse y pedir revisión humana, sin crear otra automáticamente.

#### Scenario: Falla el registro después de calcular agregados
- **WHEN** MLflow falla tras quedar persistidos los agregados y el identificador de ejecución
- **THEN** se puede completar el registro con esos agregados y esa ejecución, sin inferir

#### Scenario: Interrupción antes de guardar resultados
- **WHEN** existe una reserva iniciada pero no hay evidencia completa del resultado
- **THEN** se bloquea otra evaluación automática y se informa de la incertidumbre

### Requirement: Verificación sintética y privacidad

Los tests automáticos SHALL usar únicamente datos y paquetes sintéticos, almacenes
temporales y ningún servicio compartido. La salida pública SHALL contener solo agregados
y procedencia técnica, sin predictores, identificadores, filas, rutas personales ni secretos.
La evaluación real SHALL quedar fuera de CI y de las comprobaciones rutinarias.

#### Scenario: Puerta de calidad
- **WHEN** se ejecutan los tests o la comprobación general del proyecto
- **THEN** no se accede al CSV real, al registro final del equipo ni a su MLflow
