# Tasks

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

Plan de implementación de **#16**. Cada tarea cabe en un tramo de hasta dos horas; si se
pasa, se divide antes de ampliar el alcance. Tests primero: fallo esperado, código, verde.
Ningún test usa el CSV real ni el grupo de test.

## 1. Evaluación

- [x] 1.1 Implementar `evaluate(modelo, X, y, umbral)` devolviendo exactamente `recall`,
  `precision`, `f1`, `roc_auc` y `threshold`. Probar separación perfecta, ausencia de
  positivos predichos (`precision` igual a 0, sin excepción), el límite exacto
  `probabilidad == umbral` y que el conjunto de claves no cambia con el modelo.

## 2. Clasificador

- [x] 2.1 Implementar `build_baseline(...)` como `Pipeline` clonable sin ajustar, con
  `class_weight="balanced"` y la estrategia de IMC como argumentos. Probar que `clone`
  conserva los parámetros, que el preprocesado queda dentro del `Pipeline` y que el
  equilibrado mejora el recall frente a no usarlo en un conjunto sintético desbalanceado.
- [x] 2.2 Convertir la falta de convergencia en error. Probar con iteraciones insuficientes
  que falla y que no devuelve métricas.

## 3. Datos y ejecución

- [x] 3.1 Cargar predictores y resultado con `load_split` validando la identidad del CSV, y
  seleccionar `train` y `validation` sin tocar `test`. Probar con un CSV sintético y su
  manifiesto: tamaños correctos, `sha256` distinto rechazado y `stroke` fuera de `X`.
- [x] 3.2 Implementar `run_baseline(...)` y el comando `python -m src.baseline`. Probar que
  dos ejecuciones dan métricas idénticas, que alterar las filas del grupo `test` no las
  cambia y que no se escriben archivos.

## 4. Integración

- [x] 4.1 Añadir `task model:baseline` con `desc` y `summary`, documentar el baseline en
  `docs/` y actualizar el estado en `README.md`. Verificar con `task docs:check`.
- [x] 4.2 Ejecutar el baseline sobre el CSV verificado y recoger las cinco métricas en
  validación para la PR. Comprobar `task check` completo antes de pedir revisión.

## Workflow follow-up

- Revisa David (quien consume este trabajo) y co-revisa Juan Carlos sin bloquear, por ser
  el relevo partición → modelos.
- #17 reutiliza el modelo ajustado para la curva precisión-recall; acordar la firma con
  Juan Carlos antes de que empiece #18.
- Commit, push, PR, solicitudes de revisión y cierre de issues requieren autorización expresa.
- Tras el merge, archivar con `task spec:archive ID=train-logistic-baseline` en una PR
  pequeña. #15 no se cierra hasta que #17 esté hecha y la propuesta archivada.
