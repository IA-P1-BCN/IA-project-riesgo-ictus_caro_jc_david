# Tasks

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

Plan de implementación de **#17**. Cada tarea cabe en un tramo de hasta dos horas; si se
pasa, se divide antes de ampliar el alcance. Tests primero: fallo esperado, código, verde.
Ningún test usa el CSV real ni el grupo de test.

## 1. Selección

- [ ] 1.1 Implementar `choose_threshold(y, probabilidades, min_precision)` devolviendo el
  umbral elegido, el mínimo aplicado y las cinco métricas en ese punto. Probar el desempate
  (varios umbrales con el mismo recall máximo eligen el de mayor precisión), que un mínimo
  inalcanzable falla nombrando el mínimo en lugar de devolver el mejor esfuerzo, y el límite
  `probabilidad == umbral`.
- [ ] 1.2 Probar que la función no toca el valor por omisión: tras elegir un umbral, evaluar
  sin indicar ninguno sigue aplicando y declarando 0.5. Es el acuerdo del equipo del 15/12 y
  la premisa del spec propuesto de #18.

## 2. Curva

- [ ] 2.1 Implementar la curva sobre una rejilla de mínimos de precisión, imprimiendo por cada
  uno el umbral, recall, precisión y positivos detectados. Probar que dos ejecuciones dan la
  misma salida carácter a carácter y que no se escribe ningún archivo. Reutilizar
  `precision_recall_curve`; no recalcular métricas a mano.

## 3. Datos y ejecución

- [ ] 3.1 Implementar `run_threshold(...)` y el comando `python -m src.threshold` sobre
  `load_groups` de #16, usando solo `validation` para elegir. Probar con un CSV sintético y
  su manifiesto que alterar las filas del grupo `test` no cambia el umbral elegido, y que
  `compute_metrics` en el umbral devuelto coincide con lo que informa la selección.

## 4. Integración

- [ ] 4.1 Añadir `task model:threshold` con `desc` y `summary`, documentar la elección en
  `docs/baseline.md` y actualizar el estado en `README.md`. Verificar con `task docs:check`.
- [ ] 4.2 Anotar en `docs/agents/acuerdos.md` la decisión provisional junto a «Regla de
  selección» y el pre-acuerdo junto a «Artefacto del modelo», **sin marcar ninguna casilla**:
  las cierran #31 y #20 respectivamente.
- [ ] 4.3 Ejecutar sobre el CSV verificado y recoger la tabla para la PR, con el comando que
  la reproduce. Comprobar `task check` completo antes de pedir revisión.

## Workflow follow-up

- Revisa David (quien consume este trabajo); co-revisa Juan Carlos sin bloquear, por ser una
  decisión de equipo.
- Decisiones de equipo aplicadas, acordadas el 15/12: X = 0.13 provisional y declarada como
  decisión educativa sobre validación, no garantía clínica; 0.5 sigue siendo la referencia
  predeterminada; el umbral elegido vivirá en el paquete versionado del modelo (#20); el
  grupo `test` no se usa para elegir.
- Pendiente del equipo, sin bloquear: el acuerdo «Partición» sigue sin marcar («Falta Juan
  Carlos») y #16, #17 y #18 ya se apoyan en ese manifiesto.
- La comprobación de estabilidad entre particiones es #18, hoy cerrada sin implementación
  (`src/cross_validation.py` no existe). Mientras no exista, X = 0.13 descansa en una sola
  partición y así se declara en `design.md`.
- Commit, push, PR, solicitudes de revisión y cierre de issues requieren autorización expresa.
- Tras el merge, archivar con `task spec:archive ID=tune-baseline-threshold` en una PR
  pequeña. #15 se cierra con esa PR, no antes.
