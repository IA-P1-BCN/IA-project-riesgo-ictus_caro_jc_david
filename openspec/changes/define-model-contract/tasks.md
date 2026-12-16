# Tasks

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

Plan de implementación de **#27**, no trabajo ya ejecutado al preparar #20. Cada tarea cabe
en un tramo de hasta dos horas; si se pasa, se divide antes de ampliar el alcance. Tests
sintéticos primero: fallo esperado, código, verde. Ningún test usa el CSV real ni el test.

## 1. Escritura del paquete

- [ ] 1.1 Escribir `config.json` con versión, fecha, tipo, umbral **y su procedencia**
  (grupo y regla, o «declarado por omisión»), **las cinco métricas que esa procedencia obtuvo**,
  nombres de columnas, estrategia de IMC, semilla, **la identidad del manifiesto** (hash del
  CSV, hash de sus índices y su configuración), versiones de librerías y el commit que lo
  escribió. Probar que dos manifiestos con el mismo CSV y la misma configuración pero distinto
  reparto de `train` producen hashes de índices distintos. Probar que las métricas no salen
  del grupo de test, que los nombres salen de
  `get_feature_names_out()` y no de una lista copiada, que no hay valores de pacientes, que la
  procedencia queda escrita y que una versión nueva no sobrescribe la anterior.
- [ ] 1.2 Guardar preprocesado y modelo según el tipo (`preprocessor.pkl` y `model.pkl` o
  `model.keras`). Probar ida y vuelta de ambos tipos con un modelo sintético diminuto y que
  el estado restaurado transforma igual que el original.

## 2. Carga y comprobación

- [ ] 2.1 Implementar `load_package(ruta)` con la comprobación de nombres contra el
  preprocesado restaurado, del número contra el ancho que el modelo declara —`n_features_in_` en
  scikit-learn, `input_shape[-1]` en Keras, y la diferencia dentro del cargador—, y de la
  estrategia de
  IMC declarada contra **`bmi_strategy_`** —el estado ajustado, no el parámetro—. Probar:
  paquete correcto con cada tipo de modelo, nombres distintos con las mismas 22 columnas,
  estrategia declarada que no es
  la ajustada, parámetro mutado después del ajuste, pieza ausente y `config.json` incompleto.
  El error nombra la discrepancia y no deja un
  paquete a medio validar.
- [ ] 2.1bis Comprobar el umbral al cargar: finito, entre 0 y 1, y con procedencia
  declarada, sea «validación» con su grupo y su regla o «declarado por omisión». Probar los
  cinco rechazos —umbral ausente, no finito, fuera de 0 a 1, sin procedencia y con procedencia
  `test`— y que un umbral ausente **no** se sustituye por el 0.5 del entrenamiento: la carga
  falla en vez de servir con otro punto de corte. Probar también que un paquete con el 0.5
  declarado por omisión **sí** carga: el contrato lo admite si lo dice.
- [ ] 2.2 Comprobar versiones de librerías registradas frente al entorno, avisar —sin fallar—
  cuando el commit registrado no sea el del código en ejecución, y leer la ruta de
  `MODEL_PACKAGE_DIR`. Probar que una ruta recibida como argumento de consulta no se usa,
  que no se busca el paquete más reciente y añadir la variable a `.env.example`.

## 3. Consulta

- [ ] 3.1 Implementar `predict(paquete, X)`: transformar sin reajustar, obtener la
  probabilidad de `stroke=1` **llamando a `positive_probabilities` de `src/baseline.py`**, sin
  despachar por tipo de modelo, y aplicar el umbral del paquete. Probar el límite exacto
  `probabilidad == umbral`, que dos consultas seguidas no leen del disco, que el preprocesado
  no cambia entre consultas y que la probabilidad servida coincide con la que devuelve la vía
  de evaluación para el mismo modelo y la misma entrada. Probar la forma del resultado: una
  respuesta por fila, en el orden de entrada, que la versión y el umbral viajan una sola vez por
  consulta y no por fila, y error si el modelo devuelve un número de probabilidades distinto del
  de filas.
- [ ] 3.2 Separar las dos clases de aviso: los de `transform`, por columna y por llamada,
  acompañan a la respuesta del lote; el de IMC estimado lo deriva la función común de la columna
  que marca la ausencia, paciente a paciente, porque el preprocesado no lo emite. Probar un lote
  mixto donde solo algunos pacientes llegan sin IMC. Propagar como error las
  entradas inválidas y rechazar una probabilidad no finita o fuera de 0 a 1. Probar categoría
  válida no observada, `bmi` nulo frente a `bmi` igual a 0, `stroke` presente, valor fuera
  del catálogo y salida inválida simulada. Ningún mensaje ni log incluye valores de pacientes.

## 4. Integración

- [ ] 4.1 Registrar el paquete como artefacto de la ejecución de MLflow en `src/train.py`,
  junto a parámetros, semilla y las cinco métricas fijas de `ml-rules.md`. Probar con un
  almacén temporal que el artefacto queda asociado a la ejecución y que no se suben datos de
  entrada. Añadir `models/` a `.gitignore` si no está.
- [ ] 4.2 Documentar en `docs/` el paquete y la función común (piezas, variable de entorno,
  qué devuelve, qué falla), enlazar desde README y marcar «Artefacto del modelo» en
  `docs/agents/acuerdos.md`. Verificar con `task docs:check` y `task check`.

## Workflow follow-up

- #20 se entrega como contrato en su rama y PR propias. Revisa David (quien lo consume) y
  co-revisa Juan Carlos sin bloquear; documentación completa no es aprobación ni implementación.
- Acordar con David la firma antes de que empiece #36, para que la API no espere al modelo final.
- El umbral del baseline ya tiene un valor provisional desde #17, elegido en validación con
  la regla del equipo; el definitivo llega de #31 y los experimentos de #28-#30. Esta
  implementación no los adelanta ni autoriza a mirar el test.
- Commit, push, PR, solicitudes de revisión y cierre de issues requieren autorización expresa.
- Tras el merge, archivar en una PR pequeña. `task spec:archive ID=define-model-contract`
  **falla hoy**: pide confirmación por teclado y la tarea no pasa `--yes`, así que sale 1. Pasó
  igual al archivar #16 (PR #75) y #17 (PR #77), donde se resolvió con
  `npx -y @fission-ai/openspec@2.3.0 archive <id> --yes`. Es deuda ajena a esta propuesta y
  tiene que acabar en su propia issue. #20 no se cierra hasta que la propuesta esté archivada.
