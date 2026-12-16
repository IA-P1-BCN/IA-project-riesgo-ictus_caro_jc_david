# Spec Delta

## Purpose

Elegir el umbral del baseline con una regla declarada sobre validación, sin cambiar el valor
por omisión que ya consumen otros, y publicar la curva precisión-recall de forma reproducible.

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## MODIFIED Requirements

### Requirement: Umbral declarado y parte de la salida

El sistema SHALL aplicar un umbral declarado, con 0.5 por omisión, y SHALL incluirlo en cada
resultado aunque nadie lo haya ajustado. SHALL predecir la clase positiva cuando la
probabilidad sea igual al umbral. SHALL NOT cambiar ese valor por omisión al elegir un
umbral: el elegido SHALL suministrarse de forma explícita en cada uso.

#### Scenario: Probabilidad exactamente igual al umbral
- **WHEN** la probabilidad estimada de un paciente coincide con el umbral
- **THEN** se predice la clase positiva

#### Scenario: Elegir un umbral no cambia el predeterminado
- **WHEN** se ejecuta la selección de umbral y después se evalúa sin indicar ninguno
- **THEN** la evaluación aplica 0.5 y lo declara, igual que antes de la selección

## ADDED Requirements

### Requirement: Selección del umbral sobre validación

El sistema SHALL elegir el umbral maximizando el recall de la clase positiva entre los
umbrales cuya precisión alcance un mínimo declarado y, entre los que empaten en recall, SHALL
preferir el de mayor precisión. SHALL usar únicamente el grupo `validation`. SHALL devolver el
umbral elegido junto al mínimo aplicado y las cinco métricas en ese punto.

#### Scenario: Desempate entre umbrales con el mismo recall
- **WHEN** varios umbrales alcanzan el recall máximo cumpliendo el mínimo de precisión
- **THEN** se elige el de mayor precisión, no el más bajo

#### Scenario: Mínimo de precisión inalcanzable
- **WHEN** ningún umbral alcanza el mínimo de precisión exigido
- **THEN** se rechaza con un error que nombra el mínimo, sin devolver umbral ni métricas

#### Scenario: El grupo reservado no interviene en la elección
- **WHEN** se alteran los valores de las filas del grupo `test` y se repite la selección
- **THEN** el umbral elegido y sus métricas son idénticos

### Requirement: Curva precisión-recall reproducible

El sistema SHALL ofrecer un comando que imprima, para una rejilla de mínimos de precisión, el
umbral resultante con su recall, precisión y número de positivos detectados sobre
`validation`. SHALL producir la misma salida en ejecuciones sucesivas con los mismos datos y
semilla. SHALL NOT escribir figuras, archivos ni registros al generarla.

#### Scenario: Dos ejecuciones seguidas
- **WHEN** se ejecuta el comando dos veces sobre el mismo CSV y manifiesto
- **THEN** la salida coincide carácter a carácter y no aparecen archivos nuevos

#### Scenario: Mínimo declarado en la salida
- **WHEN** se elige un umbral con un mínimo de precisión determinado
- **THEN** la salida nombra ese mínimo, de modo que el umbral no aparezca sin su criterio
