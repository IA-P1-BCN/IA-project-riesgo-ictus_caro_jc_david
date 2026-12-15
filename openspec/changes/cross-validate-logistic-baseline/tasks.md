# Tasks

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
La planificación está completa, no la implementación de #18. #69 ya está integrada y su
interfaz comprobada; las tareas ejecutadas se marcan debajo. El código futuro seguirá TDD.

## 1. Dependencia y entorno

- [x] 1.1 Repetir fetch y comprobar integración/revisión de #69 y su interfaz pública; verificar
  que se pueden importar build_baseline, fit_baseline, evaluate y sus constantes sin copiar
  el código ni implementar #16. Si cambia el contrato, reconciliar el plan antes de continuar.
- [x] 1.2 Confirmar entorno del lockfile y prerequisitos en la copia de #18; verificar versiones
  y ejecutar los tests base antes de añadir código, distinguiendo macOS local de CI Linux.

## 2. Carga de train y validación de entradas

- [ ] 2.1 Añadir tests sintéticos primero en rojo para identidad exacta de X/y recibidos por la
  CV con load_groups(...)["train"], etiquetas binarias válidas y error de identidad incompatible;
  implementar la llamada al cargador compartido, sin duplicarlo, hasta pasarlos.
- [ ] 2.2 Probar no interferencia alterando predictores de validación/test sintéticos con
  identidad actualizada y sin cambiar pertenencias; exigir iguales entradas de CV y resultados.
  Documentar en docs/validacion-cruzada.md integridad del CSV frente a uso predictivo de reservas.

## 3. Cinco ajustes independientes y resumen

- [ ] 3.1 Escribir pruebas en rojo para estratificación, cobertura exactamente una vez,
  separación de posiciones y mínimo de cinco casos por clase; implementar cinco rondas con
  StratifiedKFold usando SEED, hasta que esos controles pasen.
- [ ] 3.2 Probar con espías/centinelas que cada fit del Pipeline recibe solo sus cuatro grupos
  y aprende su propia mediana/escala; implementar el bucle reutilizando las funciones del
  baseline y comprobar que la prueba detecta un preajuste de todo train.
- [ ] 3.3 Probar cálculos independientes de media/std con ddof=0, cinco métricas por ronda y
  umbral por defecto/personalizado, igualdad positiva y rechazo de valores inválidos antes
  de fit; implementar parámetro y resumen sin redondeo previo y documentar configuración,
  procedencia del umbral y límites, incluida la exclusión de los experimentos mínimos de MLflow.
- [ ] 3.4 Simular falta de convergencia alcanzando fit y métricas no finitas en una ronda;
  verificar que no hay resumen parcial ni ceros inventados. Probar errores seguros y
  ausencia de mutaciones del DataFrame original con entradas sintéticas.

## 4. Comando, documentación y reproducibilidad

- [ ] 4.1 Añadir CLI con --threshold y task model:cv con THRESHOLD opcional, desc/summary y
  guía de verificación; sustituir en README la fila del plan por la guía sin añadir otra fila;
  ejecutar la CLI en fixtures sintéticos por subprocess y verificar salida, códigos de error,
  rutas con espacios, umbral efectivo en las cinco rondas, ausencia de filas/probabilidades
  individuales y efectos documentados; task docs:check debe respetar README de 60 líneas.
- [ ] 4.2 Ejecutar la guía real solo con CSV verificado y manifiesto compartido disponibles;
  registrar cinco resultados y resumen con revisión, hashes y versiones, sin pacientes ni
  modelos. Comprobar hashes y fechas de datos antes/después; si falta un recurso, registrar
  la limitación sin inventar resultados ni regenerar el manifiesto compartido.

## 5. Integración y entrega

- [ ] 5.1 Ejecutar task check, validación OpenSpec estricta y escaneos de secretos del historial
  y del cambio actual; comprobar que el diff solo cubre #18 y actualizar el registro con los
  resultados observados, limitaciones y pasos siguientes.
- [ ] 5.2 Preparar entrega con autorización específica de commit/push/PR y comentario visible,
  solicitar revisión de Caro y verificar CI del SHA publicado; no confundir revisión, merge,
  cierre de issue y tarjeta. Si falta autorización, dejar explícitamente pendiente publicación.

## Workflow follow-up

- Tras revisión e integración humana, archivar el cambio en una PR pequeña según el flujo
  del proyecto y verificar el resultado; no editar openspec/specs a mano ni hacer merge.
