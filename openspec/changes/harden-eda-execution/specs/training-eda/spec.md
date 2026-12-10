# Spec Delta

## Purpose

Ejecutar y publicar el análisis descriptivo de entrenamiento de forma reproducible,
sin utilizar predictores reservados ni divulgar resultados que la política omite.

## ADDED Requirements

### Requirement: Ejecución única y secuencial
El sistema SHALL ejecutar las celdas Python guardadas del notebook en orden, con un
espacio de variables nuevo por ejecución. El comando y las pruebas SHALL utilizar el
mismo ejecutor, sin guardar salidas ni modificar el notebook.

#### Scenario: Celdas dependientes y texto no ejecutable
- **WHEN** se ejecuta un notebook con celdas Python que dependen de variables anteriores
  y celdas Markdown intercaladas
- **THEN** se comparten las variables entre celdas de esa ejecución y se ignora Markdown
- **AND** una ejecución posterior no hereda variables de la primera
- **AND** los bytes del notebook permanecen intactos

#### Scenario: Error en una celda
- **WHEN** una celda Python falla
- **THEN** se propaga el error con la identificación del notebook y la celda
- **AND** no se ejecutan las celdas posteriores ni se informa de éxito

### Requirement: Texto UTF-8 independiente del sistema
Las lecturas y escrituras de notebook, resumen y figuras SHALL declarar UTF-8.
La interpretación y la huella de las fuentes SHALL ser independientes de que la
codificación predeterminada del sistema sea UTF-8 o cp1252.

#### Scenario: Acentos y símbolos con entorno cp1252
- **WHEN** se ejecutan fuentes UTF-8 con acentos y símbolos, simulando cp1252 como valor
  predeterminado para las operaciones que omitan codificación
- **THEN** se conservan el texto y su huella esperada, sin texto mal decodificado
- **AND** la prueba distingue esa simulación de una ejecución nativa de Windows

### Requirement: Análisis exclusivo de entrenamiento
El análisis SHALL cargar el manifiesto compartido válido y seleccionar entrenamiento
antes de interpretar predictores o calcular estadísticas. No SHALL generar otra partición,
imputar, entrenar modelos ni evaluar predicciones en validación o test.

#### Scenario: Datos centinela en particiones reservadas
- **WHEN** validación y test contienen valores centinela distintos de entrenamiento
- **THEN** las estadísticas y figuras solo reflejan las filas de entrenamiento
- **AND** el CSV y el manifiesto permanecen intactos

### Requirement: Supresión del desglose de ictus por variable
Si alguna categoría de una variable tiene menos de 30 pacientes de entrenamiento,
el sistema SHALL omitir los recuentos de ictus y las tasas de todas sus categorías
en JSON, figuras y texto. SHALL conservar sus tamaños y todos los pacientes.

#### Scenario: Categoría de siete pacientes
- **WHEN** una variable contiene una categoría con siete pacientes
- **THEN** ningún recuento de ictus ni tasa de esa variable se publica, tampoco como cero
- **AND** no se ofrecen los recuentos de las otras categorías para deducirlo por resta

#### Scenario: Frontera del límite de publicación
- **WHEN** todas las categorías tienen al menos 30 pacientes
- **THEN** se permiten sus recuentos y porcentajes, identificados como resultados
  descriptivos de entrenamiento, sin garantía de anonimato ni utilidad clínica

### Requirement: Edades por categoría laboral sin extremos individuales
El resumen de edades por trabajo SHALL incluir categoría, tamaño y mediana; SHALL
omitir mínimos y máximos. La mediana SHALL omitirse si el grupo tiene menos de 30
pacientes, tanto en el JSON como en el texto mostrado.

#### Scenario: Edades en grupos de 29 y 30 pacientes
- **WHEN** se publican resúmenes laborales de tamaños 29 y 30
- **THEN** solo el grupo de 30 puede mostrar mediana
- **AND** ninguno publica mínimos ni máximos

### Requirement: Representación completa de las variables categóricas
El gráfico categórico SHALL representar todas las variables configuradas, mostrando
su desglose permitido o el motivo de supresión. Solo SHALL ocultar ejes sin variable.

#### Scenario: Octava variable configurada
- **WHEN** se configuran ocho variables y hay ocho ejes disponibles
- **THEN** ninguno de esos ejes se oculta por considerarlo sobrante

### Requirement: Artefactos ligados a sus fuentes
Los informes SHALL registrar las huellas de notebook, CSV, manifiesto, lockfile y
figuras, y las versiones de las bibliotecas utilizadas. Las pruebas SHALL detectar
fuentes o artefactos desactualizados sin necesitar el CSV real.

#### Scenario: Cambia el ejecutor compartido
- **WHEN** cambia el código del ejecutor sin regenerar el informe
- **THEN** el control de procedencia detecta la diferencia y pide regenerar los artefactos

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
