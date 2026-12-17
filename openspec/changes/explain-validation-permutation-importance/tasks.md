# Tasks

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Se marcan solo las tareas verificadas. El usuario confirmó la aplicación y la lectura completa
para identidad con cálculo exclusivo de validación. Las pruebas usan datos inventados;
la evidencia real y las limitaciones se distinguen en la guía y el registro de la entrega.

## 1. Selección segura de validación

- [x] 1.1 Escribir primero pruebas sintéticas de lectura: manifiesto reutilizado, identidad
  de partición, bytes del CSV cambiados entre lecturas y pertenencia de las filas. Implementar
  el lector de validación usando `load_split` y `partition_identity`; verificar que ninguna
  fila de entrenamiento/test alcanza al predictor y que los mensajes no revelan valores.
- [x] 1.2 Documentar el alcance de lectura y recursos en la guía de importancia: CSV completo
  para identidad, solo validación para inferencia. Verificar los ejemplos con fixtures y que
  no se crean ni modifican CSV/manifiestos; no afirmar aislamiento físico del test.

## 2. Cálculo por predictor original

- [x] 2.1 Escribir pruebas en rojo del signo de pérdida de AUC, predictor constante, nulos,
  categorías, copia de entradas y semilla. Implementar núcleo con `FEATURES`, `predict` y
  `compute_metrics`; verificar cinco repeticiones por cada predictor, media, desviación
  poblacional, ceros y negativos con cálculos controlados.
- [x] 2.2 Ensayar el núcleo con paquetes scikit-learn/Keras sintéticos de fixtures existentes.
  Verificar que archivos, pesos, preprocesador y umbral no cambian, y que no se llama a fit,
  elección de umbral, escritura de paquetes o MLflow. Documentar tolerancia de reproducibilidad.

## 3. Artefactos, ejecución y privacidad

- [x] 3.1 Añadir JSON agregado y figura SVG con tests de diez variables, línea de cero,
  rótulos, valores y procedencia. Comprobar que solo contiene agregados, sin filas, rutas
  privadas ni probabilidades individuales; que una salida inválida no produce evidencia útil.
- [x] 3.2 Implementar CLI y tarea `model:importance` con `desc`/`summary`; añadir ejemplos
  y procedimiento numerado en la guía. Verificar `--help`, rutas con espacios, env del paquete,
  CP1252, UTF-8/LF, ausencia de recursos, destinos existentes y permisos en temporales propios.
- [x] 3.3 Enlazar la guía desde la fila de modelado de README sin rehacer #47; coordinar su
  revisión con Juan Carlos. Verificar que sigue cumpliendo el presupuesto y que solo cambia
  la documentación mínima del comando; `task docs:check` y `git diff --check` correctos.

## 4. Evidencia real y conclusiones

- [x] 4.1 Antes del cálculo real, confirmar el alcance de acceso a datos con el usuario;
  verificar el CSV contra el manifiesto y el paquete final contra la ficha publicada, sin
  modificar originales. Si falta autorización o identidad, dejar explícitamente el paso
  pendiente; no sustituir el resultado real por uno sintético.
- [x] 4.2 Ejecutar el análisis autorizado exclusivamente en validación. Verificar JSON y SVG,
  signos/unidades/configuración y huellas inalteradas del paquete y manifiesto. No ejecutar
  entrenamiento, test final ni escrituras MLflow; registrar evidencia y limitaciones reales.
- [x] 4.3 Añadir exactamente tres conclusiones observadas a `docs/informe.md`, con enlaces a
  resultados y advertencias sobre causalidad, correlación y validación reutilizada. Comprobar
  que las tablas de #32 permanecen intactas y ninguna conclusión anticipa resultados de #49.

## 5. Integración de la entrega

- [x] 5.1 Ejecutar `task check`, validación OpenSpec estricta y escaneos separados de historial
  y archivos actuales/staged. Conservar resultados, avisos y diferencias macOS/Linux/Windows;
  no atribuir a esta revisión evidencias anteriores ni dar CI pendiente por correcto.
- [x] 5.2 Revisar el diff completo, los criterios de #46 y el procedimiento de reproducción;
  registrar comprobaciones y límites en el log. CP/PR a Juan Carlos autorizados por el usuario
  cuando la entrega esté terminada; verificar CI del commit publicado antes de declararlo verde.

## 6. Ajustes menores de la revisión de 4ac0da5

- [x] 6.1 Añadir `--debug` explícito con diagnóstico sanitizado. Verificar primero regresiones
  de excepciones con marcadores privados, causas encadenadas y puntos del código propio;
  conservar el código de fallo y no imprimir mensajes, locales, líneas fuente o rutas.
- [x] 6.2 Clasificar el aviso exacto de commit distinto y otros avisos, sin ocultarlos ni
  publicar mensajes arbitrarios. Verificar por tests modo conocido, desconocido y mixto;
  conservar compatibilidad de `load_warning_count` y no modificar los resultados publicados.
- [x] 6.3 Actualizar guía/evidencia de Windows atribuida a Caro, ejecutar regresión y controles,
  y registrar límites por revisión. Comprobar artefactos, datos y modelo sin cambios; no
  repetir la evaluación ni publicar estos ajustes sin autorización aplicable.

## Workflow follow-up

- La revisión técnica de #46 nombraba a Caro; el usuario pide ahora revisión a Juan Carlos.
  Aclarar el cambio en la PR, sin modificar silenciosamente la issue o sus asignaciones.
- #49 y #51 fueron cerradas por el equipo como no realizables durante esta implementación;
  no crear diapositivas ni dar un ensayo por hecho. #47 está ahora asignada a David, pero
  sigue siendo otra entrega: aquí solo se documenta el nuevo comando, no se rehace el README final.
- El merge lo realiza una persona revisora. Archivar después conforme al flujo del proyecto,
  sin editar `openspec/specs/` directamente ni cerrar #46 solo por publicar la rama.
