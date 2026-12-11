# Proposal

Autor: David Lafuente (`davidlafuentem`), con asistencia de GPT-6.1 Sol mediante OpenCode.

## Why

El EDA y la reserva compartida ya están integrados, pero no existe un preprocesado único:
baseline, red y API podrían preparar entradas de forma distinta. #11 necesita un contrato
revisable antes de implementar #13, sin aprender de validación o test.

## What Changes

- Definir diez predictores, excluir `id` y separar `stroke` antes del ajuste.
- Fijar un catálogo documentado de categorías y columnas one-hot estables, incluso para
  valores permitidos ausentes del entrenamiento; rechazar valores fuera del catálogo.
- Conservar `Other`, `Unknown`, `children` y `Never_worked` sin agrupar pacientes.
- Proponer dos métodos de IMC: mediana general y medianas en intervalos de edad aprendidos
  solo de entrenamiento. Ambos conservan un indicador de ausencia original.
- Buscar intervalos por semejanza de IMC con un árbol pequeño de regresión; comparar su
  error interno con la mediana, sin afirmar una mejora antes de medirla.
- Especificar escalado, orden de salida, errores, persistencia y pruebas contra filtraciones.

## Capabilities

### New Capabilities

- `patient-preprocessing`: validación y transformación reproducible de predictores,
  con ajuste exclusivo en entrenamiento y dos estrategias explícitas de imputación de IMC.

### Modified Capabilities

Ninguna. La reserva de #14 se consume con `src.split.load_split`, sin regenerarla ni
cambiar su especificación. No hay especificaciones principales archivadas actualmente.

## Impact

- Esta entrega #12 añade solo planificación, verificación documental y registro de decisiones.
- Implementación posterior #13: `src/preprocess.py`, `tests/test_preprocess.py` y guía de uso.
  Se reutilizarán pandas, NumPy y scikit-learn del lockfile, sin nuevas dependencias.
- Contrato para Carolay (#16/#20/#21/#27) y después API (#35/#36); Caro revisa #12,
  Juan Carlos co-revisa. No se implementan sus entregables ni se aprueba su contrato de modelo.
- Fuente externa: documentación de fedesoriano, dataset Kaggle versión 1. Se documentará
  la discrepancia `Govt_jov`/`Govt_job`, contrastada solo en entrenamiento.
- Fuera de alcance: entrenamiento de clasificadores, selección de umbral, MLflow,
  evaluación del test, cambios de partición, API, KNN, despliegue y publicación.
- Las estrategias y parámetros son una propuesta de proyecto, no aprobación del equipo
  ni evidencia de utilidad clínica. #11 no se da por cerrada con estos documentos:
  faltan implementación, revisión, integración y archivado de OpenSpec.
