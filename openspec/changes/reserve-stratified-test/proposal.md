# Proposal

## Why

La issue #14 debe adelantarse al EDA de #8 para reservar el test antes de tomar decisiones
con los datos. David aprobó 60 % entrenamiento, 20 % validación y 20 % test estratificados
por `stroke`, con semilla 42; todavía no consta confirmación del resto del equipo.

## What Changes

- Crear una única partición reproducible y guardar índices posicionales reutilizables.
- Vincular los índices al hash del CSV y a la configuración que los produjo.
- Validar cobertura, ausencia de solapamiento y proporciones de positivos similares.
- Reutilizar una partición existente compatible; rechazar datos o configuración distintos
  sin sobrescribirla silenciosamente.
- Compartir en Git el manifiesto existente, sin regenerar las pertenencias ni incluir el CSV
  o datos de pacientes. La versión de scikit-learn registra su procedencia; una diferencia
  de versión al cargarlo producirá un aviso, no un rechazo si las validaciones pasan.
- Mantener el test fuera del EDA que guía decisiones; no entrenar ni evaluar modelos aquí.

## Capabilities

### New Capabilities

- `dataset-partition`: particiones estratificadas persistidas con identidad verificable.

### Modified Capabilities

Ninguna: no hay especificaciones existentes en `openspec/specs/`.

## Impact

Implementación propuesta en `src/split.py`, tests con datos sintéticos, un comando de
Taskfile y documentación de verificación. Usa scikit-learn ya declarado; no requiere
nuevas dependencias. Solo `data/splits/manifest.json` será una excepción al contenido ignorado
de `data/`; el CSV y cualquier otro archivo de datos seguirán fuera de Git.
No modifica API, preprocesado, infraestructura remota ni dependencias de GitHub.
El adelanto de #14 está autorizado por David; no completa incidentalmente #12 o #13.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
