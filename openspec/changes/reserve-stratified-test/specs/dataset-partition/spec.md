# Spec Delta

## Purpose

Reservar entrenamiento, validación y test reproducibles para comparar los modelos
sin reutilizar pacientes entre grupos ni decidir a partir del test final.

## ADDED Requirements

### Requirement: División estratificada reproducible
El sistema SHALL dividir las filas en 60 % entrenamiento, 20 % validación y 20 % test,
estratificando por `stroke` y usando semilla 42. Para el mismo archivo y entorno
de dependencias SHALL devolver los mismos índices. El reparto admitirá el redondeo
necesario para obtener tamaños enteros.

#### Scenario: Archivo binario con suficientes positivos
- **WHEN** se divide un CSV válido con suficientes registros de ambas clases
- **THEN** se obtienen tres grupos con ambas clases y proporciones similares a la original
- **AND** la diferencia absoluta de proporción positiva respecto al total no supera
  el equivalente a un paciente positivo de cada grupo

#### Scenario: Repetición en el mismo entorno
- **WHEN** se repite la división con los mismos datos, configuración y dependencias
- **THEN** los tres conjuntos de índices son idénticos

### Requirement: Cobertura sin solapamiento
Los índices SHALL cubrir cada fila de entrada exactamente una vez, sin repeticiones,
solapamientos ni posiciones fuera del archivo. Cada grupo SHALL conservar la frecuencia
natural de las clases, sin sobremuestreo ni generación de filas.

#### Scenario: Verificación de pertenencia
- **WHEN** se combinan los índices guardados de los tres grupos
- **THEN** su unión equivale a todas las posiciones de entrada y sus intersecciones son vacías

### Requirement: Identidad y persistencia de la partición
El sistema SHALL guardar índices posicionales y metadatos de identidad: hash SHA256 del
CSV, número de filas, proporciones, semilla, versión de formato y versión de scikit-learn.
Los datos de pacientes SHALL permanecer en el CSV original; no se incluirán en el manifiesto.

#### Scenario: Uso posterior por otro modelo
- **WHEN** otro consumidor carga el manifiesto con el CSV correspondiente
- **THEN** puede seleccionar las mismas filas sin recalcular la división

#### Scenario: Manifiesto compartido por el equipo
- **WHEN** se prepara la reserva existente para compartirla en Git
- **THEN** se conserva exactamente `data/splits/manifest.json`, sin regenerar ni reescribir
- **AND** el CSV, los demás archivos de datos y los temporales permanecen excluidos de Git

### Requirement: Reutilización segura y sin sobrescritura silenciosa
Si existe un manifiesto, el sistema SHALL comprobar identidad, configuración e integridad
de los índices antes de reutilizarlo. Una discrepancia o archivo corrupto SHALL producir
un error claro sin modificar el manifiesto previo.

#### Scenario: Cambia el contenido u orden del CSV
- **WHEN** el CSV tiene otro hash aunque mantenga el mismo número de filas
- **THEN** se rechaza la reutilización y el manifiesto permanece intacto

#### Scenario: Manifiesto válido ya existente
- **WHEN** datos, configuración e índices coinciden con el manifiesto válido
- **THEN** se reutiliza sin reescribirlo ni recalcular las pertenencias

#### Scenario: Cambia la versión instalada de scikit-learn
- **WHEN** un manifiesto con versión de procedencia válida supera las comprobaciones de
  identidad, configuración e integridad, pero su versión difiere de la instalada
- **THEN** se permite la carga y se emite un aviso de la diferencia
- **AND** se conservan las pertenencias, los bytes y la fecha de modificación del manifiesto

#### Scenario: Falta una versión de procedencia válida
- **WHEN** la versión registrada no es texto o está vacía
- **THEN** se rechaza el manifiesto sin modificarlo

### Requirement: Entradas inválidas se rechazan antes de escribir
El sistema SHALL rechazar un CSV sin filas, sin `stroke`, con valores de `stroke` ausentes
o distintos de 0 y 1, con una sola clase o con clases insuficientes para la estratificación.
El error SHALL identificar el problema de entrada y no crear un manifiesto parcial.

#### Scenario: No hay suficientes casos para dividir
- **WHEN** una entrada no permite crear tres grupos estratificados con ambas clases
- **THEN** se informa del motivo y no se escribe un resultado utilizable

### Requirement: Reserva del test y privacidad
La división SHALL limitarse a asignar filas usando la etiqueta para estratificar,
sin entrenar modelos, evaluar predicciones ni mostrar registros individuales.
El test SHALL quedar identificado para excluirlo del EDA que guía decisiones.

#### Scenario: Crear la reserva antes del EDA
- **WHEN** se ejecuta la creación de particiones
- **THEN** se guarda qué filas pertenecen al test sin calcular rendimiento ni relaciones
  entre predictores y `stroke`

### Requirement: Identificadores de paciente repetidos
Si existe una columna `id`, el sistema SHALL rechazar identificadores ausentes o repetidos
antes de dividir. No SHALL eliminar registros ni permitir que un mismo identificador
aparezca en varios grupos; una estrategia por paciente requerirá una decisión posterior.

#### Scenario: Un paciente tiene varias filas
- **WHEN** dos filas comparten el mismo `id`
- **THEN** se informa del problema sin guardar una partición por filas

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
