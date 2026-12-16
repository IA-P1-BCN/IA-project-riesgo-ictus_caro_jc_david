# Spec Delta

## ADDED Requirements

### Requirement: Exportación que conserva la evidencia publicada

El sistema SHALL mezclar las ejecuciones locales con las ya publicadas, identificándolas por
`run_id`. Una fila publicada sin `run_id` SHALL sustituirse solo si la nueva repite todos sus
datos; si no, SHALL conservarse.

#### Scenario: Ejecuciones de otra máquina
- **WHEN** se exporta desde un almacén que no contiene una ejecución publicada
- **THEN** la fila publicada se conserva

#### Scenario: Mismo nombre, distinta ejecución
- **WHEN** se exporta una ejecución que solo comparte el nombre con una fila publicada
- **THEN** el CSV conserva las dos

#### Scenario: Reexportar
- **WHEN** se exporta dos veces la misma ejecución
- **THEN** el CSV contiene una sola fila de ella
