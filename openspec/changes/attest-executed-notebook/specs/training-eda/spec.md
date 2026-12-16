# Spec Delta

## Purpose

Que la huella del notebook acredite el notebook que realmente se ejecutó, de modo que el
control de procedencia del informe no pueda atribuirse una fuente que no corrió.

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## ADDED Requirements

### Requirement: Huella del notebook efectivamente ejecutado

La huella del notebook SHALL corresponder al notebook que el ejecutor interpretó en esa
ejecución, y SHALL NOT proceder de una ruta fijada en el código. El ejecutor SHALL comunicar
a las celdas qué notebook ejecuta; si esa indicación falta, el notebook SHALL recurrir a su
ruta en el repositorio.

#### Scenario: Se ejecuta un notebook en otra ruta
- **WHEN** se ejecuta una copia del notebook situada fuera de `notebooks/`, con alguna celda
  distinta de la del repositorio
- **THEN** el informe declara la huella de esa copia
- **AND** no declara la del notebook del repositorio, que no produjo esos agregados

#### Scenario: Celdas ejecutadas a mano
- **WHEN** las celdas se ejecutan en orden sin el ejecutor compartido, que es como las abre
  Jupyter
- **THEN** la huella se calcula sobre el notebook del repositorio y el resumen se publica igual

#### Scenario: Notebook del repositorio
- **WHEN** se ejecuta el notebook del repositorio con `task eda:run`
- **THEN** la huella coincide con la que ya publicaba el informe: la corrección no altera los
  artefactos de un árbol correcto
