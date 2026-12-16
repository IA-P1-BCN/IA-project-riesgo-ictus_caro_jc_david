# Tasks

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

Plan de implementación de **#13**, no trabajo ejecutado por preparar #12.
Cada tarea está pensada para un tramo de hasta dos horas; si excede ese esfuerzo,
dividirla antes de ampliar alcance. Tests sintéticos primero: comprobar el fallo esperado,
implementar y comprobar el éxito. No usar CSV real en tests o CI.

## 1. Entrada y catálogo

- [x] 1.1 Crear los fixtures de diez predictores y validación de esquema en
  `tests/test_preprocess.py`; implementar el validador en `src/preprocess.py`.
  Verificar errores concretos ante `stroke`, columnas ausentes/adicionales/duplicadas,
  tabla vacía, numéricos inválidos y nulos fuera de IMC; comprobar que `id` no se usa y
  que no se modifica el DataFrame original. Documentar entradas en `docs/preprocesado.md`.
- [x] 1.2 Definir catálogo único y codificación de columnas fijas. Probar las 16 categorías,
  etiqueta válida ausente en ajuste, rechazo de `Govt_jov`, capitalización y espacios,
  conservación de `Unknown`/`Other` y advertencia por columna sin mutar estado.
  Documentar procedencia, excepción `Govt_job` y límite de cobertura en la misma guía.

## 2. Mediana e indicador

- [x] 2.1 Implementar la estrategia `median` con indicador permanente `bmi_missing`.
  Verificar mediana manual con 20/30/40, ausencia futura cuando train no tenía nulos,
  equivalencia de `None`/`NaN`/`pd.NA`, conservación de IMC conocidos y rechazo de todos
  ausentes. Documentar el método y el significado del indicador junto a esos tests.
- [x] 2.2 Añadir fixture de reserva sintética cargada por `src.split.load_split` y seleccionar
  train por posiciones antes del ajuste. Probar que cambios centinela de IMC/edad en
  validación/test no alteran estadísticas, ni CSV/manifiesto temporales; documentar
  selección de filas y separación de `stroke`, sin crear otro cargador o generador real.

## 3. Grupos de edad y comparación interna

- [x] 3.1 Implementar evaluación de mediana y candidatos de 2/3/4/5 hojas con cinco pliegues
  internos y semilla 42, según el diseño. Probar con un oráculo independiente el MAE
  ponderado por número de casos y que cambiar IMC ocultados no altera el ajuste de ese
  pliegue. Documentar kg/m², candidatos, exclusión de ocultados y alcance del diagnóstico.
- [x] 3.2 Implementar selección y reajuste de `age_tree` con todos los conocidos de train.
  Probar en datos sintéticos dos intervalos con IMC distintos y soporte suficiente,
  igualdad repetida de cortes/medianas/MAE, bordes `<=`/`>`, edades fuera del rango observado
  y preservación de IMC disponibles. Documentar que no se garantiza optimalidad global.
- [x] 3.3 Probar e implementar respaldos: menos de cinco conocidos, insuficiente soporte
  para dividir, edad constante, IMC constante, empate numérico y falta de mejora interna.
  Verificar mediana general, motivo correcto y ausencia de falsos resultados de CV;
  documentar el mínimo operativo 30 y la tolerancia, sin presentarlos como garantía clínica.

## 4. Salida común y reutilización

- [x] 4.1 Componer el estimador de scikit-learn con ambas estrategias y escalado aprendido
  después de imputar. Probar medias/escalas contra cálculos independientes, constantes,
  22 columnas en orden exacto, nombres, 0/1 sin escalar, matriz densa finita `float32`,
  detección de desbordamiento y orden de entrada irrelevante. Documentar interfaz y salida.
- [x] 4.2 Verificar `NotFittedError`, estrategia inválida, `fit_transform`, clonación para
  pliegues independientes y transformaciones repetidas sin mutación. Añadir prueba de
  serialización/restauración temporal propia con igual salida y sin filas en el estado;
  documentar que no se cargan pickle ajenos ni se promete compatibilidad entre versiones.

## 5. Integración y entrega de #13

- [x] 5.1 Completar el procedimiento numerado en `docs/preprocesado.md`: rama/revisión de #13,
  entorno, tests sintéticos, ejemplo reproducible de ambas estrategias, resultados esperados,
  efectos locales y qué hacer si falla. Enlazar la guía desde README y referenciar el catálogo
  único y la hipótesis del EDA, sin reimplementar reglas en notebooks o tocar #20/#27.
  Verificar enlaces con `task docs:check` y ejecutar el ejemplo sintético documentado.
- [x] 5.2 Ejecutar `uv run pytest -q tests/test_preprocess.py`, `task check` y OpenSpec estricto;
  inspeccionar cambios, escanear secretos de archivos nuevos/modificados además del historial
  y registrar resultados/límites reales en `PROJECT_LOG.md`. Verificar que CSV, manifiesto,
  dependencias, informes EDA y código de otros entregables no cambian. CI solo se declarará
  correcto tras observarlo en el commit publicado con autorización específica.

## 6. Aclaraciones de revisión de #67

- [x] 6.1 Reproducir con selección interna simulada y reajuste real los casos de máximo
  de cinco grupos que termina en uno o dos. Añadir recuento efectivo y motivo específico
  cuando no se divide, sin cambiar medianas, cortes, selección ni salida; verificar con
  pruebas sintéticas e imputaciones esperadas, incluidos respaldos de mediana general.
- [x] 6.2 Aclarar los filtros de advertencias de Python y su captura por llamada en la guía.
  Probar la deduplicación de un ejemplo Python aislado desde la misma línea y una advertencia
  por transformación real con captura explícita, sin cambiar filtros de producción.
  Documentar también la diferencia entre máximo seleccionado y grupos efectivos.
- [x] 6.3 Ejecutar suite dirigida, `task check`, OpenSpec estricto y análisis de secretos
  de archivos actuales además del historial. Registrar resultados y limitaciones, sin
  tocar CSV, reserva, consumidores #20/#27/#36 ni publicar cambios sin autorización.

## Workflow follow-up

- #12 se entrega como contrato en su rama y PR propias. Revisa Caro y co-revisa Juan Carlos;
  documentación completa no significa aprobación humana o implementación.
- #13 requiere una nueva solicitud de implementación y su rama/PR separadas. Acordar con
  Carolay la adopción de la interfaz y la comparación posterior de clasificadores, sin
  ampliar ni reasignar sus issues. No ejecutar evaluación final de test en esta entrega.
- Commit, push, PR, solicitudes de revisión, cambios de tarjetas y cierre de issues requieren
  la autorización correspondiente; no son tareas implícitas del ajuste local.
- Tras integración humana y aceptación de #13, archivar este cambio mediante el flujo del
  proyecto en una entrega autorizada. #11 no está terminada hasta cumplir implementación,
  revisión, integración y archivado; no editar `openspec/specs/` manualmente.
