# Spec Delta

## Purpose

Entregar el modelo ya entrenado junto a su preprocesado y su configuración, de forma que
cualquier consumidor obtenga la misma predicción con el mismo umbral, o un error explícito,
sin reajustar nada ni exponer datos de pacientes.

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## ADDED Requirements

### Requirement: Paquete versionado con modelo, preprocesado y configuración

El sistema SHALL entregar el modelo como un paquete identificado por una versión, con el
modelo entrenado, el objeto de preprocesado ya ajustado y una configuración. SHALL excluir
registros de pacientes del paquete. SHALL conservar las versiones anteriores sin
sobrescribirlas.

#### Scenario: Paquete completo y sin pacientes
- **WHEN** se escribe un paquete tras un entrenamiento
- **THEN** contiene modelo, preprocesado ajustado y configuración, y no contiene filas,
  identificadores ni valores de pacientes

#### Scenario: Entrenamiento posterior
- **WHEN** se entrena otra vez con distinta configuración
- **THEN** se escribe una versión nueva y la anterior permanece legible, sin mezclar
  preprocesado de una versión con el modelo de otra

### Requirement: Configuración que declara la procedencia de la versión

La configuración SHALL declarar versión, fecha, tipo de modelo, umbral y su procedencia, las
métricas que esa procedencia obtuvo, nombres de las columnas de entrada del modelo, estrategia
de IMC, semilla, **la identidad del manifiesto de partición** (hash del CSV y su
configuración, no la versión de esquema), versiones de las librerías y el commit que lo
escribió. Las métricas SHALL ser las cinco fijas que publica `baseline-training` y SHALL NOT
proceder del grupo de test.

#### Scenario: Versión auditable después
- **WHEN** se inspecciona la configuración de un paquete escrito hace semanas
- **THEN** puede saberse con qué datos, con qué partición exacta, semilla y umbral se obtuvo,
  y qué métricas alcanzó, sin abrir el modelo ni volver a entrenar

#### Scenario: Métricas de un grupo reservado
- **WHEN** las métricas declaradas proceden del grupo de test
- **THEN** el paquete se rechaza: el test se mira una sola vez y no acredita versiones

### Requirement: Paquete independiente del tipo de modelo

El sistema SHALL representar con la misma estructura un modelo de scikit-learn y uno de
Keras, declarando su tipo en la configuración. Los consumidores SHALL cargar y consultar el
paquete sin conocer ese tipo ni importar la librería del otro.

#### Scenario: Cambio de modelo final sin tocar la API
- **WHEN** la versión entregada pasa de la regresión logística a la red densa, o al revés
- **THEN** la carga y la consulta siguen la misma interfaz y el consumidor no cambia su código

### Requirement: Entradas de inferencia iguales al contrato de predictores

El sistema SHALL aceptar los diez predictores de `patient-preprocessing` con sus nombres del
dataset. SHALL ignorar `id` y rechazar `stroke`. `bmi` SHALL ser el único predictor que admite
ausencia, expresada como nulo. Los consumidores SHALL NOT construir ni enviar las 22 columnas
preparadas: el paquete las produce con su propio preprocesado.

#### Scenario: IMC desconocido declarado como ausencia
- **WHEN** llega un paciente sin IMC y el valor se envía como nulo
- **THEN** se imputa el IMC aprendido en entrenamiento, `bmi_missing` vale 1 y la respuesta
  advierte de que el IMC es estimado

#### Scenario: Cero no significa ausencia
- **WHEN** llega `bmi` con valor 0
- **THEN** se rechaza por la regla de IMC positivo, sin tratarlo como dato ausente

### Requirement: Función de inferencia común, cargada una sola vez

El sistema SHALL ofrecer una función para cargar un paquete y otra para consultarlo, usadas
por API, evaluación y notebooks. La carga SHALL ocurrir una vez al arrancar el proceso y
SHALL NOT repetirse por petición. La ruta del paquete SHALL proceder de la configuración del
entorno; SHALL NOT proceder de una petición ni elegirse automáticamente entre los disponibles.

#### Scenario: Varias consultas con un paquete cargado
- **WHEN** se consultan dos lotes seguidos con el mismo paquete cargado
- **THEN** no se vuelve a leer del disco, las estadísticas del preprocesado no cambian y la
  misma entrada produce la misma salida

#### Scenario: Origen del paquete no negociable
- **WHEN** una petición indica otra ruta o versión de paquete
- **THEN** se ignora esa indicación y se responde con el paquete cargado al arrancar

### Requirement: Probabilidad obtenida con la función común ya publicada

La consulta SHALL transformar con el preprocesado ajustado y SHALL NOT reajustarlo. La
probabilidad de `stroke=1` SHALL obtenerse con la función común que publica
`baseline-training`; el paquete SHALL NOT despachar por su cuenta entre `predict_proba` y
`predict` ni normalizar la salida con código propio.

#### Scenario: La probabilidad servida es la misma que se midió
- **WHEN** se consulta un paciente con el modelo del paquete y se obtiene su probabilidad por
  la vía de la evaluación
- **THEN** ambas coinciden, de modo que el umbral se aplique sobre la misma magnitud con la
  que se eligió

### Requirement: Umbral propio de la versión e inmutable en inferencia

El sistema SHALL guardar en la configuración el umbral que esa versión aplica y SHALL asignar
la clase positiva cuando la probabilidad de `stroke=1` alcanza ese umbral. Un umbral enviado
en la consulta SHALL ignorarse, y la respuesta SHALL informar del umbral realmente aplicado;
SHALL NOT descartarse en silencio ni quedar editable desde un formulario. El umbral SHALL NOT
elegirse ni ajustarse con el test.

#### Scenario: Umbral aplicado desde el paquete
- **WHEN** la probabilidad estimada es igual al umbral de la versión
- **THEN** la clase devuelta es positiva y el umbral aplicado se informa junto a la respuesta

#### Scenario: Umbral propuesto por el cliente
- **WHEN** la consulta incluye su propio umbral
- **THEN** no se aplica, la respuesta informa del umbral de la versión cargada y quien
  consulta puede ver que el suyo no se usó, en vez de creer que se respetó

### Requirement: Compatibilidad comprobada al cargar el paquete

El sistema SHALL comprobar al cargar que los nombres de columnas declarados coinciden con los
que produce el preprocesado restaurado y con los que espera el modelo, que la estrategia de IMC
declarada es la del preprocesado restaurado, y que las versiones de librerías registradas
coinciden exactamente con las del entorno. SHALL fallar en la carga, no
en la primera consulta, indicando la discrepancia. Contar 22 columnas SHALL NOT bastar como
comprobación.

#### Scenario: Preprocesado de otra versión del contrato
- **WHEN** el preprocesado restaurado produce nombres distintos de los declarados
- **THEN** la carga falla nombrando la discrepancia y el proceso queda sin modelo disponible,
  sin atender consultas con un paquete a medio validar

#### Scenario: Estrategia de IMC declarada que no es la ajustada
- **WHEN** la configuración declara una estrategia de IMC y el preprocesado restaurado se
  ajustó con otra
- **THEN** la carga falla: con `bmi` como único ausente admitido, imputar con un estadístico
  distinto del declarado cambia en silencio la predicción de cada paciente sin IMC

#### Scenario: Entorno con otras versiones de librerías
- **WHEN** cualquier versión registrada al entrenar difiere de la del entorno, aunque sea en
  el último número
- **THEN** la carga falla indicándolo, sin dar por buena la restauración, y la salida nombra
  el remedio: volver a escribir el paquete con el entorno actual

### Requirement: Commit del código avisado al cargar, no exigido

Si el commit registrado en la configuración no es el del código en ejecución, el sistema SHALL
avisarlo nombrando ambos, y SHALL NOT impedir la carga por ello. La comprobación es más débil
a propósito que la de librerías: `src/` cambia a diario y exigir igualdad dejaría ilegible todo
paquete al commit siguiente.

#### Scenario: Paquete escrito por otro commit del proyecto
- **WHEN** el paquete se escribió con otro commit, y librerías y nombres de columnas coinciden
- **THEN** la carga avisa nombrando ambos commits y continúa: un cambio en `src/` que conserve
  los nombres no se detecta de otro modo, y quien audite necesita saberlo

### Requirement: Umbral comprobado al cargar, no al primer paciente

El sistema SHALL comprobar al cargar que la configuración declara un umbral finito entre 0 y 1
y que registra su procedencia. Declarar el umbral por omisión, sin mirar datos, SHALL ser una
procedencia válida. SHALL fallar en la carga cuando la procedencia falte, cuando el umbral no
sea interpretable como probabilidad o cuando declare haberse elegido con el grupo de test.

#### Scenario: Umbral ausente o fuera de rango
- **WHEN** la configuración no trae umbral, o trae un valor no finito o fuera de 0 a 1
- **THEN** la carga falla nombrando el campo y el proceso queda sin modelo disponible

#### Scenario: Umbral sin su procedencia
- **WHEN** el umbral no declara ni el grupo ni la regla con que se eligió, ni que se declaró
  por omisión
- **THEN** la carga falla: un umbral sin criterio no puede auditarse después

#### Scenario: Umbral elegido con el grupo reservado
- **WHEN** la configuración declara que el umbral se eligió mirando el grupo `test`
- **THEN** la carga falla y el paquete se rechaza, aunque el valor esté en rango

#### Scenario: Umbral declarado por omisión
- **WHEN** la configuración trae 0.5 y declara que es el valor por omisión, sin elegirlo
- **THEN** el paquete carga: empaquetar un modelo sin ajustar el umbral es legítimo si el
  paquete dice que no se ajustó

### Requirement: Un umbral inválido nunca se sustituye por el predeterminado

El sistema SHALL NOT sustituir un umbral ausente o inválido por el valor por omisión del
entrenamiento. Servir con 0.5 cuando se esperaba un umbral ajustado es una predicción distinta
de la acordada, no un valor de respaldo.

#### Scenario: Configuración sin umbral en un paquete por lo demás válido
- **WHEN** falta el umbral pero el resto del paquete supera sus comprobaciones
- **THEN** la carga falla igualmente y no se atiende ninguna consulta con 0.5

### Requirement: Salida con clase, probabilidad y advertencias

El sistema SHALL devolver por paciente la clase, la probabilidad de `stroke=1` y las
advertencias emitidas por el preprocesado. SHALL comprobar que esa probabilidad es finita y
está entre 0 y 1. Las advertencias, los mensajes de error y los registros de ejecución
SHALL NOT incluir valores de predictores ni identificadores de pacientes.

#### Scenario: Categoría válida sin ejemplos en entrenamiento
- **WHEN** un paciente trae una categoría permitida que no se observó al ajustar
- **THEN** la respuesta incluye la advertencia de esa columna, sin rendimiento acreditado para
  ese caso, y la advertencia nombra la columna sin el valor recibido

#### Scenario: Consulta registrada sin datos de salud
- **WHEN** se atiende una consulta correcta y se registra su ejecución
- **THEN** el registro permite saber qué versión respondió, sin predictores ni identificadores

### Requirement: Fallo seguro en lugar de predicción inventada

Ante un paquete ausente o que no superó su comprobación, una entrada inválida o una
probabilidad fuera del rango esperado, el sistema SHALL responder con un error que identifique
la causa. SHALL NOT devolver una clase por defecto, otro modelo de respaldo ni una probabilidad
estimada por otro medio.

#### Scenario: Salida no interpretable como probabilidad
- **WHEN** el modelo devuelve un valor no finito o fuera de 0 a 1
- **THEN** se responde con error y no se deriva ninguna clase de ese valor

#### Scenario: Sin modelo compatible
- **WHEN** no hay paquete cargado o su comprobación falló
- **THEN** las consultas responden que el servicio no está listo, sin predecir
