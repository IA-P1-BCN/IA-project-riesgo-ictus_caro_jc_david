# baseline-cross-validation Specification

## Purpose

Medir la variación del baseline de clasificación de antecedentes de ictus mediante cinco
rondas reproducibles dentro de entrenamiento, sin filtrar aprendizaje desde las reservas.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Requirements

### Requirement: Reserva de entrenamiento como única población evaluada

La evaluación SHALL usar únicamente los pacientes asignados a train en el manifiesto
compartido validado. SHALL NOT usar validación externa o test para ajustar, puntuar o elegir
configuración. La comprobación de integridad del CSV completo SHALL conservarse.

#### Scenario: Filas reservadas no influyen en las métricas
- **WHEN** cambian los predictores de validación externa y test de una copia sintética y se
  actualiza coherentemente su identidad de archivo sin cambiar train o las pertenencias
- **THEN** los resultados de las cinco rondas permanecen idénticos

#### Scenario: Identidad de datos incompatible
- **WHEN** el CSV y el manifiesto no corresponden a la misma versión
- **THEN** se rechaza la ejecución antes de ajustar o puntuar un clasificador

### Requirement: Entrada idéntica a la reserva del baseline

La CV SHALL recibir los mismos predictores y etiquetas de train que el baseline común,
incluidos tipos, columnas y orden. SHALL NOT mantener una ruta alternativa de preparación.
Preparar o seleccionar validación externa al cargar SHALL NOT implicar usarla en ajustes
o métricas de CV.

#### Scenario: Paridad de entrada
- **WHEN** se ejecutan baseline y CV sobre el mismo CSV verificado y manifiesto
- **THEN** los predictores y etiquetas de train recibidos por la CV son idénticos a los
  del baseline, sin concatenar validación externa o test

### Requirement: Cinco rondas estratificadas reproducibles

El sistema SHALL formar cinco grupos internos estratificados por stroke con mezcla y
semilla 42. Cada paciente de train SHALL evaluarse una vez, separado de los cuatro grupos
que ajustan esa ronda. SHALL exigir al menos cinco pacientes de cada clase en train.

#### Scenario: Cobertura y separación de pacientes
- **WHEN** se ejecuta la evaluación con suficientes pacientes de ambas clases
- **THEN** cada ronda contiene ambas clases, no comparte pacientes entre ajuste y
  comprobación, y las cinco partes de comprobación cubren train exactamente una vez

#### Scenario: Clase con soporte insuficiente
- **WHEN** una clase de train contiene menos de cinco pacientes
- **THEN** se devuelve un error claro sin producir un resumen aparentemente válido

### Requirement: Aprendizaje independiente por ronda

Cada ronda SHALL ajustar desde cero preprocesado y clasificador solo con sus cuatro grupos
de entrenamiento, utilizando la estrategia median acordada. El quinto grupo SHALL
transformarse sin reajuste. SHALL NOT prepararse todo train antes de separar las rondas.

#### Scenario: Mediana propia del grupo de ajuste
- **WHEN** un paciente reservado para comprobar una ronda contiene un IMC extremo conocido
- **THEN** ese valor no participa en la mediana o escalas aprendidas en esa ronda

### Requirement: Configuración común del baseline sin selección adicional

La ejecución SHALL reutilizar la configuración común del baseline y admitir un umbral
declarado, 0,5 por defecto, igual en las cinco rondas. La clase positiva SHALL ser stroke=1
y la igualdad con el umbral SHALL clasificarse positiva.
SHALL NOT buscar hiperparámetros, seleccionar imputación o ajustar el umbral con los grupos
de comprobación. La configuración usada SHALL declararse en la salida.

#### Scenario: Frontera de clasificación
- **WHEN** una probabilidad de stroke=1 coincide exactamente con el umbral declarado
- **THEN** se cuenta como predicción positiva al calcular las métricas

#### Scenario: Umbral suministrado expresamente
- **WHEN** se ejecuta con umbral 0,75
- **THEN** las cinco rondas aplican y declaran 0,75 sin optimizarlo; el resultado se
  identifica como otra configuración, no como la referencia predeterminada de 0,5

#### Scenario: Umbral inválido
- **WHEN** el umbral es booleano, no finito o está fuera de 0 a 1
- **THEN** la ejecución falla antes del primer ajuste sin producir un resumen

### Requirement: Resumen de las cinco métricas y su variación

La salida SHALL incluir las cinco métricas comunes por ronda y media y desviación estándar
poblacional de recall y F1, con el mismo peso por ronda. SHALL identificar semilla, número
de rondas y tamaños de ajuste/comprobación. SHALL NOT presentar la desviación como intervalo
de confianza, evaluación de test o rendimiento clínico.

#### Scenario: Agregación verificable
- **WHEN** existen cinco valores finitos de recall y cinco de F1
- **THEN** se calculan media aritmética y desviación con divisor cinco antes de redondear
  para mostrar, sin recalcular la métrica sobre predicciones mezcladas de todas las rondas

### Requirement: Fallos no producen métricas parciales válidas

El sistema SHALL detener la evaluación ante errores de esquema, etiquetas inválidas,
falta de convergencia o métricas no finitas en cualquier ronda. SHALL NOT sustituir errores
por ceros o excluir rondas fallidas del promedio. Los errores SHALL excluir datos de pacientes.

#### Scenario: Ajuste sin convergencia
- **WHEN** una de las cinco rondas no converge
- **THEN** se informa del fallo y no se devuelve un resumen de éxito de cuatro rondas

### Requirement: Ejecución local sin persistencia de pacientes o modelos

La ejecución SHALL mostrar solo configuración y agregados, sin guardar filas, identificadores,
probabilidades individuales, modelos o preprocesadores. SHALL NOT modificar CSV/manifiesto,
crear nuevas reservas o escribir en servicios externos. La evidencia documental SHALL separar
resultados realmente ejecutados de expectativas y pruebas sintéticas.

#### Scenario: Integridad y privacidad
- **WHEN** termina una ejecución sobre una copia aislada de datos
- **THEN** CSV y manifiesto conservan contenido y fecha; la salida no contiene pacientes,
  y no se crean artefactos de modelos, registros de MLflow o peticiones de red
