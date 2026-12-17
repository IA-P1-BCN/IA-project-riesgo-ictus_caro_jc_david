# Tasks

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

Cada casilla se limita a implementación y preparación con datos sintéticos;
ninguna autoriza consultar el test real. TDD: demostrar primero el fallo previsto y después
el éxito. Reutilizar `synthetic_patients`/`write_csv` de `tests/test_baseline.py` y el patrón de
MLflow temporal de `tests/test_train.py`, sin importar fixtures con efectos de otro módulo.
Cada tarea debe caber en unas dos horas; si no cabe, dividirla antes de ampliar alcance.

## 1. Selección y preparación sin acceso al test

- [x] 1.1 Definir el esquema de ficha en `src/final_evaluation.py` y documentarlo en
  `docs/evaluacion-final.md`: commits previos, ejecución de origen, versión y hashes de
  piezas, política de alarma. Tests de ficha incompleta, commit ausente, archivo alterado
  sin commit y huella distinta; verificar que no se abre CSV ni se registra MLflow.
- [x] 1.2 Implementar `preflight` reutilizando `load_package` una sola vez. Probar paquetes
  sintéticos scikit-learn y Keras, modelo con umbral no predeterminado y entorno incompatible.
  Verificar que no llama a inferencia, ajuste ni creación de reserva. Documentar la confianza
  necesaria para cargar pickle y que el éxito no equivale a aprobación de #31.

## 2. Cálculo de agregados con el paquete ya ajustado

- [x] 2.1 Validar CSV/manifiesto mediante `load_split`, contrastar `partition_identity` y los
  bytes efectivamente usados, y seleccionar solo train/test originales por posiciones
  ordenadas. Probar cambios de CSV/índices, lectura alterada y centinelas en validación;
  no modificar `load_groups` ni `src/split.py`. Documentar lectura completa frente a uso
  evaluativo del test, sin afirmar aislamiento físico.
- [x] 2.2 Evaluar con `predict` y `compute_metrics`, sin duplicar preprocesado ni métricas.
  Tests de paridad con inferencia del paquete en ambos tipos de modelo, orden/cardinalidad,
  límite probabilidad igual al umbral y ausencia total de `fit`, `train`, `choose_threshold`
  y escritura del paquete. Documentar las entradas/salidas del evaluador.
- [x] 2.3 Obtener matriz de test con filas reales/columnas predichas `[0, 1]`, cantidades,
  diferencias firmadas y alarmas para las cuatro medidas. Probar valores conocidos calculados
  independientemente, límite exacto 0,05, valores vecinos y test mejor que train. Verificar
  que `threshold` no genera una diferencia de rendimiento; documentar unidades y ejemplo.

## 3. Una única consulta y evidencia recuperable

- [x] 3.1 Reservar exclusivamente el intento por identidad de CSV/índices en registro
  temporal. Test con dos procesos sobre el mismo directorio: exactamente uno alcanza la
  inferencia de test. Test de segundo intento con otra candidata/nombre. Documentar alcance
  local del bloqueo y exigir registro/operador designados, sin opción de forzar repetición.
- [x] 3.2 Guardar `result.json` y recibo mediante escritura atómica UTF-8/LF, con procedencia
  y solo agregados. Añadir `.final-evaluation/` a `.gitignore`. Probar fallo antes/después de
  guardar, recibo corrupto y reserva incompleta: bloquean nueva inferencia. Verificar que
  no se persisten probabilidades, filas, valores centinela ni rutas personales. Documentar
  estados y tratamiento humano de los intentos inciertos.

## 4. Registro final sin contaminar validación

- [x] 4.1 Registrar en MLflow temporal `ictus-final-test`, con métricas de test, train,
  diferencias, etiquetas y artefacto agregado del diseño. Verificar una sola ejecución,
  `source_run_id`/hashes y paquete intacto. Ejecutar el exportador de validación contra ese
  almacén sintético y confirmar que no mezcla resultados finales; documentar ambos destinos.
- [x] 4.2 Implementar `publish_saved_result`: fallo de registro después de conservar el ID
  permite completar la misma ejecución solo desde agregados, sin cargar modelo ni CSV.
  Probar caída entre creación de run y persistencia de ID: se detiene, no crea otro run.
  Probar métricas ya enviadas discordantes: error sin sobrescribir evidencia. Documentar
  recuperación separada de reevaluación; ensayo sin servicios remotos.

## 5. Comando seguro y comprobaciones de integración sintéticas

- [x] 5.1 Añadir CLI y tarea `model:evaluate-final` con `desc`/`summary`, preparación por
  defecto y confirmación explícita de evaluación. Enlazar la guía desde README sin tocar
  la regla de selección de Caro. Tests subprocess con rutas con espacios, argumentos
  incompletos y ausencia de confirmación: no leen CSV ni escriben MLflow/registro.
- [x] 5.2 Completar guía numerada: requisitos, rama/commit, ensayo sintético, datos de
  entrada, resultados esperados, efectos locales/remotos y parada ante fallo. Comprobar
  cp1252 de consola, UTF-8/LF en disco y conservación de CSV/manifiesto/modelo; ejecutar
  `task docs:check` y `tests/test_portabilidad.py`. Windows nativo: Caro, solo con fixture
  sintético, sin usar la reserva real para verificar portabilidad.
- [x] 5.3 Ensayo completo con CSV/paquetes sintéticos y MLflow temporal para ambos tipos
  de modelo; verificar no ajuste ni mezcla train/validation/test, intento único, alarmas,
  recuperación y privacidad. Ejecutar `task check`, OpenSpec estricto, `git diff --check`
  y Gitleaks de historial y archivos actuales por separado. Registrar resultados reales y
  limitaciones; no marcar #32 completada por estos ensayos.

Estado actualizado del 17/12/2026: 5.2 completada con la revisión de Caro sobre `8ab75fd`,
Windows 11/Git Bash, 49/49 tests del evaluador y `task check` con 480 correctos/3 omitidos.
Caro confirma LF, preparación sin CSV/registro final y política de alarma. Evidencia y enlace
de revisión en `docs/evaluacion-final.md`. El CI Linux de `8ab75fd` también es correcto.
Los ajustes posteriores del manejo de Git se validan aparte; no se atribuyen a esa revisión.
Completar estas tareas preparatorias no significa que se haya ejecutado el test real.

## Workflow follow-up

- Antes de implementar, volver a comprobar frescura y cambios de #30/#31; mantener David
  como responsable de #32 y Caro como revisora, sin implementar entregables ajenos.
- Caro confirmó la política de alarma al aprobar `8ab75fd`. El criterio de selección y la
  candidata final pertenecen a #31; ninguna prueba sintética los decide. Cambios posteriores
  no se consideran revisados por esa aprobación automáticamente.
- Antes de evaluar realmente: #31 cerrada/integrada y decisión documentada; paquete
  original de procedencia conocida disponible; ficha registrada antes del acceso a test;
  entorno compatible verificado; operador/registro/almacén únicos acordados.
- Explicar al usuario qué test se revelará y qué registros/artefactos se escribirán, con
  destino exacto, privacidad, costes si hay red y ausencia de reversión del conocimiento
  del resultado. Obtener permiso específico para esa única ejecución; aún no concedido.
- Ejecutar la evaluación real solo tras ese permiso. Inspeccionar evidencia y recuperación
  sin repetir inferencia; #45 consume los agregados sin ejecutar otra evaluación.
- Commit, push, PR/comentarios, tarjetas y archivado requieren sus permisos específicos.
  No usar `Closes #32` hasta cumplir también la evaluación real y su revisión, no solo el
  plan/código. Archivar después de la integración y verificación correspondientes.
