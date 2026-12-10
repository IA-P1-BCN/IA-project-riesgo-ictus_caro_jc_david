# Registro del proyecto

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode
para la propuesta y Antigravity para una revisión preliminar con las limitaciones indicadas.

## 2026-12-09 · Plan de #14: reserva estratificada

- David autorizó adelantar #14 antes del EDA y actualizar la base local.
- Se actualizó la rama de #8 mediante fast-forward a `94f7a17`, conservando sus cambios.
  #14 se prepara en un worktree separado, rama `feat/14-stratified-data-split`, desde esa base.
- Propuesta: `openspec/changes/reserve-stratified-test/`, con motivación, especificación,
  diseño y tareas. No se ha implementado el módulo ni generado índices.
- Decisión aprobada por David: 60/20/20 estratificado por `stroke`, semilla 42;
  todavía no consta confirmación de Carolay y Juan Carlos.
- Verificación: OpenSpec en modo estricto válido; `task docs:check` correcto;
  cuatro artefactos de planificación completos. No equivale a implementación verificada.
- AGY revisó con `gemini-4-hydrogen-medium`: reportó aproximadamente 28,1k tokens de
  entrada y 3,1k de salida. No hay ahorro neto de GPT medido.
- Límite de esa revisión: el wrapper evaluó una entrega implementada y usó `main` local
  antiguo, incluyendo cambios heredados. La falta de código es esperada en esta fase;
  `git diff origin/main --stat` confirmó que no hay cambios de código respecto a la base.
  Su informe no se acepta como veredicto material del plan. Usar `BASE=origin/main`
  y una revisión con alcance explícitamente adecuado en la siguiente fase.
- Pendiente: revisión del plan, implementación con tests sintéticos y verificación real
  con el CSV aprobado. No se han ejecutado tests de una implementación inexistente.
- Sin commits, pushes, PRs, modificaciones de tarjetas ni otras escrituras remotas.

### Revisión independiente y consumo de AGY

- A petición de David, se revisaron sin AGY el plan y la evidencia de su llamada anterior.
- La [bitácora de consumo](docs/agy-token-log.md) conserva contadores, problemas de base
  y objetivo, limitaciones de medición y un protocolo de evaluación propuesto, no activado.
- Conclusión del plan: enfoque coherente; concretar esquema del manifiesto y política
  de versiones antes de implementar. Verificar coherencia hash/lectura y límites de `id`.
- No se ha demostrado ahorro neto: falta referencia comparable de consumo GPT.
  AGY queda pausado en este trabajo; sin nuevas llamadas ni cambios de configuración global.
- Se corrigieron en la guía del ejecutor las afirmaciones no justificadas sobre coste fijo
  y resultados idénticos. No se modificaron scripts ni se implementó la partición.
- Checks de esta revisión: `task docs:check`, validación OpenSpec estricta y
  `git diff --check` correctos. Son comprobaciones documentales, no tests de implementación.

## 2026-12-10 · Implementación local de #14, sin AGY

- Base comprobada con fetch: `HEAD` y `origin/main` siguen en `94f7a17`.
  Se preservan el notebook y los cambios de #8 en su worktree separado.
- Entorno: `uv sync --frozen`, sin cambiar dependencias ni `uv.lock`; Python 3.12,
  macOS arm64, usuario no root. No se instalaron herramientas globales.
- Trabajo: `src/split.py` genera o carga un manifiesto con identidad validada y publica
  sin reemplazo. `task data:split` expone el comando; guía en [docs/particion.md](docs/particion.md).
- TDD observado: primera ejecución falla porque falta `src`; después 4 tests pasan.
  La segunda fase falla por ausencia de persistencia y la tercera por ausencia de CLI.
  Tras implementar, pasan las respectivas regresiones; no se aceptó cualquier error como evidencia.
- La revisión detectó un error de redondeo en la comprobación de tamaños para 15 filas:
  se reprodujo con un test y se corrigió compartiendo la fracción derivada con el generador.
- Pruebas: **50 tests de partición**, únicamente fixtures sintéticos. Cubren reparto,
  estratificación, identidad, JSON/índices inválidos, idempotencia, rutas con espacios,
  publicación concurrente simulada y fallo de publicación con punto de ejecución verificado.
  También pasó la comprobación nativa de directorio sin escritura en macOS, restaurando sus permisos.
- Suite completa local: `task test` → **66 passed**. Ruff (reglas y formato), documentación,
  especificación y validación del backlog pasan por separado; `git diff --check` correcto.
- `task check` se detuvo porque falta `shellcheck`. También falta `gitleaks`, por lo que
  no se ha completado la auditoría automática de secretos. No se debilitaron los checks.
- Verificación con el CSV aprobado: hash confirmado por `task data:fetch`, sin nueva descarga.
  La copia local procede del CSV ya verificado del worktree de #8; no se cambió el original.
  Resultado: entrenamiento 3066 filas / 149 ictus registrados (4,86 %), validación 1022 / 50
  (4,89 %), test 1022 / 50 (4,89 %). Son recuentos de estratificación, no métricas predictivas.
- Repetición real: contenido, tamaño, inode y fecha del manifiesto sin cambios. Huella del
  manifiesto observado: `db4867b1a59dd43d96736815eec1223f5130b981ca6a3e48a46216fa75a4691a`.
  CSV y manifiesto están ignorados por Git. No se evaluó ningún modelo.
- Fuente de configuración: `src/split.py`; decisión y estado de confirmación en los acuerdos.
  El JSON local es la identidad de las pertenencias utilizadas; los consumidores deben cargarlo,
  no repetir su propio reparto. El notebook de #8 ya remite a los acuerdos y no genera otra división.
- Documentación de AGY conservada por solicitud explícita de David; no se invocó AGY en esta sesión.
- Pendientes: autorización para instalar `shellcheck` y `gitleaks` y repetir `task check`;
  confirmación/revisión de Carolay y Juan Carlos y CI de la revisión publicada (todavía inexistente).
  Linux y Windows no se han verificado; no se afirma equivalencia con la prueba nativa de macOS.
- Sin commits, pushes, PRs, archivado de OpenSpec, cierre de issues ni cambios de tarjetas.

### Cierre de comprobaciones locales de #14

- Con autorización de David se instalaron ShellCheck 0.12.0 y Gitleaks 8.30.1.
- `task check` completo pasa: Ruff, ShellCheck, **66 tests**, Gitleaks sobre 16 commits
  (sin hallazgos), documentación, OpenSpec y backlog. La auditoría del historial no cubre
  por sí sola los archivos nuevos o cambios sin commit; se distingue su alcance.
- Gitleaks también analizó una copia temporal de los 16 archivos nuevos o modificados
  de la entrega, sin CSV ni entorno virtual: sin hallazgos. No se copió contenido fuera
  del alcance del proyecto ni se guardó un informe con secretos. La copia temporal se eliminó.
- CI remoto sigue sin ejecutarse para esta entrega, que no está publicada. No se hicieron
  commits, pushes, PRs, merge ni archivado de la propuesta.

### Preparación de publicación de #14

- David autorizó commit, push y apertura de PR hacia `main`, con revisión de `carovasq`.
  Se comprobó su identidad y acceso al repositorio; no se autoriza ni realiza merge.
- Fetch previo: la base sigue en `94f7a17`, sin cambios remotos nuevos respecto a la entrega.
- Alcance: partición #14 y documentación de consumo AGY expresamente solicitada por David.
  CSV, manifiesto, entorno, registro privado de cuota y configuración personal quedan fuera de Git.
- El CI existente se activa al abrir la PR. Sus resultados y la revisión humana están pendientes
  en el momento de escribir esta entrada; no se confunden con los checks locales.
- No está instalada la automatización completa de estados del Project; existe la de etiquetas
  bloqueadas al cerrar/reabrir issues. No se ha configurado otra ni modificado tarjetas.
