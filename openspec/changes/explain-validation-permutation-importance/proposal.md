# Proposal

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Why

La issue #46 exige un gráfico de importancia por permutación y tres conclusiones para el
informe. El modelo final ya existe y el test ya se evaluó: falta explicar qué entradas utiliza
el paquete sin volver a entrenar ni reutilizar el test reservado.

## What Changes

- Añadir análisis sobre **validación**, permutando cada uno de los diez predictores originales
  antes del preprocesado ajustado. La importancia será AUC original menos AUC tras permutar,
  con cinco repeticiones por predictor y semilla 42.
- Reutilizar `load_split`, `partition_identity`, `load_package`, `predict`, `FEATURES` y
  `compute_metrics`; no crear otro reparto, otra preparación ni otro cálculo de probabilidades.
- Registrar solo agregados y procedencia en JSON y un SVG bajo `reports/figures/`; incluir
  las diez entradas, incertidumbre entre permutaciones y valores negativos sin ocultarlos.
- Añadir tres conclusiones al informe **después** de obtener el resultado real y distinguir
  importancia predictiva, causalidad y limitaciones por variables correlacionadas.
- Añadir pruebas sintéticas, una tarea documentada y una guía de reproducción. La propuesta
  no autoriza ejecutar datos reales: la aplicación posterior deberá confirmar el alcance de
  lectura del CSV y mantener el cálculo exclusivamente en validación.

## Capabilities

### New Capabilities

- `validation-permutation-importance`: interpretación reproducible de un paquete ajustado
  sobre validación, con procedencia y sin aprendizaje ni exposición de pacientes.

### Modified Capabilities

Ninguna: se consumen los contratos de partición, paquete y métricas sin cambiar sus requisitos.

## Impact

- Previsto: `src/importance.py`, `tests/test_importance.py`, `Taskfile.yml`, guía de importancia,
  figura y JSON agregado; ampliación acotada de `docs/informe.md` para #46.
- En README solo se propone enlazar la nueva guía desde la fila de modelado, como exige la
  documentación de comandos. No se rehace la portada ni se entrega el README final de #47;
  esa modificación mínima debe coordinarse con Juan Carlos.
- No se esperan dependencias nuevas: numpy, pandas, matplotlib y scikit-learn ya están en el
  lock. No cambiar paquete, umbral, particiones, API, MLflow ni los agregados finales de #32.
- Fuera de alcance: diapositivas #49, ensayo #51, SQLite, Docker, despliegue, selección de
  variables, calibración o recomendaciones clínicas. No se promete una clasificación causal.
