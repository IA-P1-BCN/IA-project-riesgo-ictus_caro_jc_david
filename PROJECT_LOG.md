# Decisiones y aprendizaje del proyecto

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Registro breve de decisiones y evidencia; el estado del trabajo vive en las issues y el tablero.
Las guías contienen los procedimientos: no se duplican aquí.

## 17/12/2026 · Ajustes de redacción solicitados en PR #112 (#47, #44)

- Caro revisó `5204167` y solicitó cambios de redacción: estados de PR que caducarían al
  fusionar, exceso de instrucciones en el informe y ubicación del enlace didáctico. Sus
  comprobaciones de cifras, enlaces y formato en Windows corresponden a esa revisión.
- README conserva 59 líneas, recupera `task` y coloca la guía didáctica en Documentación.
  H5 declara documentos disponibles y demo/ensayo cancelados, sin afirmar revisión pendiente
  o ensayo realizado. Evaluación describe contenido disponible; el estado de gestión y los
  checks se consultan en sus fuentes, sin copiar estados efímeros a los documentos finales.
- Informe reducido a resultados y tres pasos breves de comprobación; se retiran la tabla de
  seguimiento y la evidencia local de revisión. El procedimiento detallado ya está en la
  descripción de PR #112; la evidencia histórica se conserva en este registro y en la PR.
- Verificación local: README 59 líneas; doce anclas locales contrastadas con encabezados,
  regla de selección intacta y tablas/matriz idénticas a la fuente original. `task check`:
  **699 correctos, sin omisiones**, tres avisos conocidos y resto de controles correcto.
- Ajustes documentales locales sin commit/push; CI y nueva revisión de Caro pendientes.
  Render no se cambia: Caro se encarga de aportar su evidencia. No se repiten cálculos reales,
  se alteran artefactos/modelo/datos ni se cambian tarjetas o el estado de la PR.

## 17/12/2026 · Entrega documental conjunta de #47 y #44

- Alcance conjunto confirmado por el usuario: README final y comprobación de la historia
  de informe/README, sin repetir cálculos ni incluir otras implementaciones. Fetch confirma
  #111 integrada en `1e805ff`; nueva rama `docs/47-final-readme` desde esa revisión, limpia
  al inicio. #45/#46 cerradas; #47 es la última sub-issue de #44, sin otras PR abiertas.
- README de 59 líneas: resultados de test enlazados a su fuente, regla de selección intacta,
  comando API con paquete explícito, SQLite declarado y cinco hitos separados. H5 no se marca
  completo: documentación preparada y demo/ensayo cancelados según comentarios de #48/#49/#51,
  aunque GitHub registre sus cierres como completados. No se simula una presentación o revisión grupal.
- Se actualiza `docs/evaluacion.md` con evidencia por criterio y límites, y `docs/informe.md`
  con cobertura de #44/#47, requisitos y procedimiento numerado. En `docs/api.md` se corrige
  el aviso del ejemplo: con `task api`, la petición válida sí guarda entradas y predicción.
  `Taskfile.yml` enlaza la revisión final desde el resumen de `docs:check`, aclarando sus
  límites; no se añade ningún comando ni se cambia su ejecución.
  Se preservan atribuciones del equipo y la asistencia de IA; no se altera comportamiento.
- #109 aporta configuración Render y prueba local limitada, pero no URL ni prueba pública
  posterior en sus comentarios. No se declara servicio público verificado ni se contacta
  Render. Revisión grupal, cinco propuestas aplicadas aún sin archivar y conciliación del
  tablero quedan separadas. #44/#47 siguen en Backlog; no se escriben tarjetas/configuración.
- Comprobación documental: cinco hitos H1–H5, regla anterior exacta, tablas/matriz idénticas
  a `docs/evaluacion-final.md`, resumen README y umbral contrastados con fuentes existentes.
  `task docs:check` detectó inicialmente 61 líneas; simplificar el encabezado didáctico dejó
  59, sin borrar su enlace. Procedimiento reproducible en `docs/informe.md`.
- `task check` local: **699 correctos, sin omisiones**, tres avisos conocidos; Ruff/formato,
  ShellCheck, documentación, OpenSpec y backlog correctos. Python 3.12.11/macOS arm64,
  entorno del lockfile reutilizado sin instalaciones o cambios de dependencias. Los tests
  usan fixtures/temporales; el paquete final solo recibe pacientes inventados en integración.
- Sin CSV real, reevaluación, entrenamiento real, arranque manual, Docker o despliegue;
  sin commit/push/PR. CI de la entrega y revisión final de Caro pendientes de publicación.
  Diff de código/datos/artefactos vacío y escaneos separados de historial y archivos actuales
  sin hallazgos; los escáneres no garantizan ausencia absoluta de secretos.

## 17/12/2026 · Ajustes menores de revisión de PR #111 (#46)

- Se atienden las dos sugerencias no bloqueantes de Caro: `--debug` explícito, con tipos y
  puntos del código sin mensajes/valores/rutas; avisos separados entre diferencia conocida
  de commit y otros, sin silenciarlos. JSON futuro conserva el total y añade los recuentos.
- Regresión reproducida al ejecutar el módulo real: Python lo identifica como `__main__`
  y faltaban sus ubicaciones en el diagnóstico. Corregido sin exponer nombres de archivos.
  Casos de causas encadenadas, mensajes privados, éxito y avisos conocidos/desconocidos/mixtos
  y de otra categoría: 17 correctos. Fixtures sintéticos, sin recalcular análisis real.
- Evidencia Windows de Caro incorporada con enlace y revisión exacta `4ac0da5`:
  79 correctos/una omisión prevista, AUC y 50 pérdidas idénticos, SVG idéntico. No equivale
  a verificación Windows del diagnóstico nuevo ni a aprobación formal de la PR.
- `task check` local: **699 correctos, sin omisiones**, tres avisos conocidos; Ruff, formato,
  ShellCheck, documentación, OpenSpec y backlog correctos. Se corrigió previamente una línea
  demasiado larga detectada por Ruff. Procedimiento del diagnóstico en `docs/importancia.md`.
- Ajustes locales sin commit/push; CI y Windows de estos cambios pendientes. No se repite
  inferencia real ni se modifican artefactos publicados, paquete, partición o evaluación final.
  Diff de recursos protegidos vacío; Gitleaks de historial y archivos actuales sin hallazgos,
  OpenSpec estricto, comprobación documental y `git diff --check` correctos.

## 17/12/2026 · Importancia por permutación de validación (#46)

- Aplicación autorizada del plan; antes de continuar, pull `--ff-only` solicitado hasta
  `5b3aa25`, preservando cambios locales. Integrados Render, SQLite y formulario; no cambian
  partición, modelo o dependencias. #49/#51 cerradas por el equipo, #47 reasignada a David:
  no se crean diapositivas ni se amplía aquí la entrega del README final.
- TDD: fallo inicial por módulo ausente, luego por núcleo, orquestador y CLI ausentes;
  36 pruebas nuevas con sintéticos, paquetes sklearn/Keras y permisos POSIX reales en temporal
  propio sin privilegios. Método y procedimiento numerado en `docs/importancia.md`.
- Cálculo real autorizado solo en validación: 1.022 pacientes, 50 positivos; AUC 0,8453909465,
  coincidente con el paquete. Cinco mezclas por predictor, semilla 42. Edad: pérdida media
  0,2436; hipertensión/IMC: cerca de 0,0119; se conservan ceros y negativos, sin causalidad.
  JSON/figura trazables y tres conclusiones añadidas al informe; tablas de test intactas.
- Huellas y mtime de CSV, manifiesto, ficha, paquete, lock y evaluación previa sin cambios.
  SVG reproducido desde agregados y comprobado visualmente sin truncamientos. No se repite
  el test, no se reentrena ni se escribe MLflow. README: solo un enlace a la guía del comando.
- El control final encontró espacios al final de líneas de geometría del SVG. Regresión
  reproducida y normalización en el generador; artefactos iniciales conservados en temporal.
  La regeneración con la misma validación dio agregados idénticos; solo cambiaron las huellas
  del generador y SVG. No se modificó evidencia publicada ni se debilitó la comprobación.
- `task check` local: **682 correctos, sin omisiones**, tres avisos conocidos; controles
  estáticos/documentales correctos y OpenSpec estricto válido con ambas CLI disponibles.
  Revisión de Juan Carlos, Windows nativo y CI del commit publicado pendientes en este punto;
  no se presentan como verificados por esta ejecución macOS. CP/PR autorizados, sin merge.
- Publicado `3ce22aa` en PR #111, revisión solicitada a Juan Carlos por indicación de David.
  `task check` del commit exacto y CI Linux `50131209189`: 682 correctos, sin omisiones,
  todos los controles correctos. Se cierran las tareas de verificación del plan, conservando
  Windows nativo/revisión humana como límites explícitos. No se hace merge ni se cambian tarjetas.

## 17/12/2026 · Propuesta de interpretación por permutación (#46)

- Fetch confirma `main` `544b785`, con #108 y #107 integradas. #46 y #49 están desbloqueadas;
  el ensayo #51 sigue dependiendo de las diapositivas. Rama nueva de #46 desde esa base.
- Se inspeccionan los contratos de partición/paquete y los lectores existentes. Propuesta
  `explain-validation-permutation-importance`: diez predictores originales, validación,
  pérdida de AUC, cinco permutaciones por predictor y semilla 42; sin ajuste ni reutilizar test.
- Solo se comprueba existencia del CSV y paquete, sin abrir pacientes ni cargar el modelo.
  El lector previsto acreditará los mismos bytes que analiza: el lector de grupos general
  relee el CSV y el lector final selecciona train/test, por lo que no se reutilizan a ciegas.
- Método, procedencia, riesgos y doce tareas escritos; propuesta pendiente de aplicación,
  sin código nuevo, métricas, gráfico o conclusiones inventadas. La presentación #49 deberá
  distinguir los resultados ya publicados de la importancia todavía pendiente.
- El usuario autoriza CP y revisión a Juan Carlos cuando las entregas estén terminadas;
  no se publica todavía la planificación ni se hace merge. Cuatro artefactos completos,
  validación estricta correcta con la CLI disponible y la 2.3.0 del proyecto, documentación
  y whitespace correctos; escaneo separado del plan/log sin hallazgos. No se ejecutan tests
  de comportamiento porque todavía no hay implementación. El cálculo real deberá confirmar
  su alcance de acceso a validación.

## 17/12/2026 · Informe de rendimiento (#45), preparación local

- Rama `docs/45-performance-report` desde `origin/main` `03da46e`, con la API ya integrada.
  Se prepara `docs/informe.md` a partir de los agregados publicados por Juan Carlos en #32:
  métricas, matriz, alarma train-test y límites. No se repite evaluación ni se carga el CSV.
- Las tablas originales de `docs/evaluacion-final.md` siguen siendo fuente del resultado;
  el informe las transcribe con procedencia y explica categorías, unidades e incertidumbre.
  No incluye la importancia de variables de #46 ni modifica el README de #47.
- Procedimiento de comprobación en `docs/informe.md`. `task docs:check` y `git diff --check`
  correctos. Comparación automatizada: ambas tablas idénticas a `origin/main`; matriz de
  1.022 pacientes, 50 positivos reales, 276 positivos predichos y 38 detectados. Recall,
  precisión y F1 derivables de esos recuentos coinciden con el redondeo publicado.
  No se recalcula AUC ni se accede a pacientes. Revisión de Juan Carlos pendiente. Sin publicación.

## 17/12/2026 · README como portada e índice

- Fetch sin cambios nuevos en `main` (`3298444`); revisión local sobre `53c8ed9`.
  Se separan preparación, comprobación y uso de la API. Se enlazan los detalles del modelo,
  conservando la regla de selección, la guía del equipo y el resultado del test ya realizado.
- Verificación documental: `task docs:check` correcto (60 líneas y enlaces existentes),
  `git diff --check` correcto; comandos contrastados con `task --summary setup`,
  `task --summary check` y `task --summary api`.
  Para revisar: abrir README, seguir los enlaces de API/modelo/Windows y repetir esos controles,
  que solo leen archivos; si fallan, corregir el enlace o texto antes de publicar.
- No se ejecutan instalación, entrenamiento ni inferencia por esta edición documental.
  Sin cambios de código ni repetición de tests; sin commit, push o cambios en la PR.

## 17/12/2026 · Ajustes locales tras la revisión de API

- Se revisa la aportación de Caro sobre `7011ffa`; fetch sin novedades en `main` (`3298444`).
  Se recuperan `task` y el formato de README, se añaden ejemplos PowerShell 5.1 y se reduce
  el relato duplicado entre guía, registro y PR, manteniendo atribución y evidencia por versión.
- Cuatro regresiones fallan primero por ausencia de `charset=utf-8` en respuestas 200/422/503/500.
  Se centraliza su declaración en `_json_response`, sin cambiar cuerpos, inferencia ni modelo.
  Verificación reproducible, incluidos PowerShell y tildes: `docs/api.md`, pasos 4–7.
- `UV_NO_SYNC=1 task check` local en macOS/Python 3.12.11: **610 tests correctos**, sin omisiones,
  incluidos 116 de API; tres avisos conocidos. Ruff/formato, ShellCheck, documentación,
  OpenSpec, backlog y Gitleaks de historial correctos. Los ensayos de CLI comprueban también
  el charset sobre HTTP real. PowerShell no está disponible en este Mac: ejecución nativa
  de los ejemplos y CI de estos cambios pendientes. Sin commit, push, comentarios ni merge.

## 17/12/2026 · Guion operativo de demo (#50), preparación local

- Preparado inicialmente en `docs/50-live-demo-guide` desde `origin/main` `03da46e`.
  David autoriza después una sola PR para #45 y #50: se incorpora el guion a
  `docs/45-performance-report`, conservando el borrador original de #50 y commits separados.
- `docs/demo.md` documenta arranque, health, paciente inventado, lectura de salida y cierre.
  Plan B por terminal sin Internet y segundo portátil, sin predicciones ficticias; no sustituye
  las diapositivas #49 ni el ensayo humano #51. No se modifica el README de #47.
- `task docs:check`, whitespace y cuatro tests CLI correctos en macOS, sin omisiones.
  Entorno de dependencias compartido con la entrega API, sin sincronizar ni cambiar el lock.
  Petición exacta del guion verificada por HTTP real: health 200, predict 200, UTF-8 y error 422;
  paquete sin cambios y cierre del servidor propio. JSON de bash/PowerShell idéntico al de API.
- Ensayo adicional con `UV_OFFLINE=1` y proxies externos inválidos en el proceso servidor,
  conservando acceso local: correcto. No equivale a bloquear toda salida de red del sistema;
  desconexión física, segundo portátil y PowerShell nativo no ensayados. No se da #51 por hecho.
- Fetch previo a publicación sin novedades en `main`. PR #107 de Docker revisada: no modifica
  estos archivos, pero sus ensayos también ocupan el puerto 8000 y no deben ejecutarse a la vez.
  Automatización de tarjetas no acreditada; no se instala ni se cambian tarjetas.

## 17/12/2026 · API #34–#37: implementación y publicación

Resumen del registro de esta sesión, abreviado tras la revisión; evidencia original en la
[PR #106](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/pull/106).

- Alcance conjunto autorizado, rama desde `6f4e384`; borrador previo de #35 preservado.
  Se aplica `define-local-prediction-api`: validación compartida, carga única y delegación
  en `src.model_package.predict`, sin aprendizaje ni respaldo ficticio. TDD de componentes
  y errores seguro; integración con pacientes inventados sin modificar pesos ni archivos.
- `httpx`/`httpcore` añadidos sin cambiar versiones previas. EDA regenerado con autorización,
  aislamiento y entrenamiento verificado: estadísticas y cuatro SVG idénticos; solo cambia
  `uv_lock_sha256`. No se evalúa el test reservado ni se modifica el modelo.
- La sonda CLI confundía TIME_WAIT con un servidor ajeno; SO_REUSEADDR corrige la prueba.
  Entrega `81d334e`, después sincronizada con `main` `3298444` en `7011ffa`; único conflicto:
  README, conservando documentación del equipo. No se fusiona la PR en `main`.
- `7011ffa`: 606 tests correctos, sin omisiones, en local macOS y CI Linux; tres avisos conocidos.
  Ruff, ShellCheck, documentación, OpenSpec, backlog y Gitleaks sin hallazgos en sus alcances.
- Caro informa sobre `7011ffa` en Windows 11/PowerShell 5.1: 112 tests API correctos, comprobación
  completa con 603 correctos y tres omisiones preexistentes; arranque y HTTP 200/422 correctos.
  [Evidencia publicada](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/pull/106#issuecomment-7809087709), no ejecución propia ni validación de cambios posteriores.
- Automatización de tarjetas no acreditada; no se instala ni se cambian tarjetas como efecto
  lateral. Procedimiento técnico de reproducción: `docs/api.md`.

## 17/12/2026 · Ajustes locales tras la aprobación de Caro en #103

- David pide aplicar los dos ajustes de la nueva revisión. Fetch sin novedades; rama
  `feat/32-final-test-evaluation` limpia sobre `8ab75fd`, PR abierta con aprobación de Caro.
- Se incorpora la evidencia publicada por Caro para ese commit: Windows 11/Git Bash,
  49/49 tests del evaluador, preflight sin CSV/registro final, `task check` con 480 correctos
  y 3 omitidos, LF e identidad de bytes correctos. Confirma la política de alarma.
  Se marca completada la tarea preparatoria 5.2; 12/12 tareas preparatorias, no cierre de #32.
- El `git show` binario de `_selection` ahora suprime stderr y convierte OSError y
  CalledProcessError al mismo ValueError seguro que `_git`, con mensaje único compartido.
  No se decodifican ni recortan los bytes: se conserva la comparación exacta de la ficha.
- TDD observado: las dos regresiones de errores fallan antes del ajuste y pasan después;
  otro caso confirma que un salto de línea añadido sigue rechazándose. No se alcanza carga
  del modelo, lectura de CSV ni inferencia después del fallo de Git.
- `task check` local completo correcto: **486 tests**, incluidos 52 del evaluador, Ruff,
  ShellCheck, documentación, OpenSpec y backlog; Gitleaks del historial sin hallazgos.
  Aviso de obsolescencia MLflow/SQLAlchemy conservado, sin silenciarlo.
- Evidencia Windows/aprobación/CI anteriores corresponden solo a `8ab75fd`. La revisión nueva
  todavía no está publicada ni ejecutada en CI o Windows nativo al preparar esta entrada.
  David autoriza después commit y push, nueva solicitud de revisión a Caro y comentario de
  actualización en #103, con aviso de notificaciones e historial persistente. No autoriza
  merge ni evaluación del test real; ambos permanecen sin ejecutar.

## 17/12/2026 · Preparación de publicación para revisión de #32

- David autoriza expresamente commit, push y PR hacia `main` de los 13 archivos de esta
  entrega, con revisión de Caro, CI y referencias parciales a #32. Se informa de las
  notificaciones/historial de GitHub. No autoriza consultar el test real ni hacer merge.
- Fetch previo confirma `origin/main` en `9e93137`, base local actualizada, sin PR abierta
  de esta rama. Se conservan las copias/stashes previos; no se incluyen otras entregas.
- Verificación local disponible: `task check` completo con 483 tests; OpenSpec estricto,
  documentación y diff correctos; Gitleaks de historial y archivos actuales sin hallazgos.
  El aviso MLflow/SQLAlchemy permanece visible. Windows nativo sigue pendiente de Caro.
- La ficha de selección se registra antes de cualquier consulta del test. Tras el commit
  se comprobará su preparación mediante `preflight`, sin abrir CSV ni registrar MLflow.
  CI de la revisión publicada y revisión humana pendientes al escribir esta entrada.
- La PR usará `Refs #32`, no `Closes #32`: aún no se ha realizado la evaluación real.

## 17/12/2026 · Paquete y Run ID recibidos; ficha previa de #32

- David pide continuar #32 después de revisar y aprobar #102. #100 aporta el paquete final
  versionado (`fef3bc1`) y #102 el Run ID original (`9e93137`); esta rama incorpora ambos.
  El conflicto de `.gitignore` al incorporar #100 se resuelve preservando su excepción para
  el modelo final y la exclusión del registro de evaluación; copia/stash conservados.
- #102 solo cambia documentación; aprobación del commit `d4a9cfb` con 432 tests locales y
  CI correctos. El ID completo se acepta como procedencia declarada por Juan Carlos;
  no se ha consultado su base MLflow original. No se confunde con el futuro ID de evaluación.
- Los tres hashes coinciden con #100; el paquete carga, su identidad de partición coincide
  con el manifiesto y responde a tres pacientes inventados sin modificar archivos. No se
  abre CSV real ni se evalúa el grupo de test en esas comprobaciones.
- Preparada `reports/final_selection.json`: decisión `f274e2f`, versión/hashes del paquete,
  Run ID original y política de alarma acordada para proponer a Caro. Prueba de coherencia
  con el paquete, documentación y commit de decisión; sin cambiar las tres piezas del modelo.
- #101 se cierra como no planificada por decisión de tiempo del equipo; no se implementa
  la procedencia automática ni se añade un archivo al paquete dentro de #32.
- La ficha aún necesita commit autorizado. La comprobación previa no debe eludir ese
  requisito. Revisión de Caro/Windows nativo pendientes. Se proponen destinos locales de
  registro/MLflow en la guía, sin crearlos y sin tomar la propuesta por autorización.
- Solo se comprueba existencia del CSV fuera del worktree y ausencia de MLflow/registro
  finales en esta rama; no se leen filas. La evaluación real requiere permiso específico
  después de confirmar entradas, destino y efecto irreversible de revelar el test.
- Verificación local posterior: `task check` completo correcto con **483 tests** (49 del
  evaluador), Ruff, ShellCheck, documentación, OpenSpec y backlog. Gitleaks del historial sin
  hallazgos; aviso MLflow/SQLAlchemy no silenciado. CI del código nuevo y Windows pendientes.

## 16/12/2026 · Integración de #99 en la rama de #32

- David autoriza sincronizar con `main` y avanzar hasta terminar #32. Se refresca el remoto:
  `ae15bd7` integra #99; #30/#31 cerradas y `red-optuna` elegida en README por `f274e2f`.
- Se conserva copia verificada de los 12 archivos locales y stash específico de #32; avance
  rápido autorizado `343d950` a `ae15bd7`, sin commit de entrega ni reescritura de historia.
  Al reaplicar solo entra en conflicto el enlace del README: se conserva íntegro el contenido
  nuevo de Caro y se añade la guía de #32. Copia/stash se conservan, no se borran.
- Nuevas estrategias de desbalance y exportación por run_id integradas sin modificar su código.
  El evaluador mantiene inferencia del paquete original y MLflow final separado. La tarea
  nueva delega los valores por omisión de CSV/manifiesto en Python, sin duplicarlos en YAML.
- `uv sync --frozen` comprueba el entorno local sin cambios de dependencias. `task check`
  tras integrar: **481 tests correctos**, Ruff, ShellCheck, docs, OpenSpec y backlog;
  Gitleaks de historial sin hallazgos. El aviso MLflow/SQLAlchemy sigue explícito.
- Búsqueda solo de nombres/metadatos en los worktrees y sus `models/`, `mlruns/` y
  `mlartifacts/`: no aparece el paquete elegido `2026-12-16-red-optuna-4c5e184c`.
  La fila publicada no tiene run_id completo. No se inventa el identificador ni se reentrena
  para sustituir el paquete original. Relevo concreto documentado en la guía de #32.
- Bloqueos actuales: entrega del paquete original y su procedencia por Juan Carlos,
  ficha registrada con permiso, revisión de Caro/Windows nativo y autorización informada
  de la consulta real con destino MLflow/registro acordados. No se abre el test real ni se
  ejecuta inferencia o escritura en recursos reales. #32 no se declara terminada.
- Sin commit de entrega, push, PR/comentarios, cambio de tablero, archivado ni cierre remoto.

## 16/12/2026 · Implementación y ensayo exclusivamente sintéticos de #32

- David autoriza ejecutar la implementación con datos sintéticos, no el test real ni la
  publicación. Fetch sin novedades: `origin/main` sigue en `343d950`; rama propia conservada.
  #31 continúa abierta; no se interpreta «In progress» como desbloqueo ni permiso de evaluar.
- Entorno local `.venv` propio con `uv sync --frozen`, sin modificar el entorno de otras ramas.
  Implementado `src/final_evaluation.py`: ficha/commits y hashes previos, paquete cargado una
  vez, inferencia compartida, métricas comunes y diferencia decimal train menos test.
- Registro exclusivo por CSV/índices antes de inferir, agregados locales atómicos UTF-8/LF,
  una ejecución final separada en MLflow y recuperación sin cargar modelo ni abrir CSV.
  CLI/Task en preparación por defecto, sin dependencia de `mlflow:init`; guía y enlace README.
- TDD observado: falta de módulo, cargador, cálculo, evaluación/registro y CLI antes de su
  implementación. 48 tests nuevos con fixtures sintéticos: paquetes scikit-learn/Keras,
  historia Git temporal ficticia, SQLite/artefactos temporales, paridad, ausencia de ajustes,
  cardinalidad/orden, alarmas, privacidad, corrupción, fallos y dos procesos competidores.
- Se detecta y reproduce un defecto local de recuperación: un recibo terminado sin run_id
  podía crear otra ejecución. Se corrige con validación de estado/ID; regresión correcta.
  Se corrige la conversión numérica tras seleccionar grupos y preparaciones incompletas de
  pruebas (versión alternativa, experimento de validación y localización del recibo),
  repitiendo hasta comprobar el componente previsto, no aceptar cualquier error.
- `task check` completo correcto: **458 tests**, Ruff, ShellCheck, docs, OpenSpec y backlog;
  Gitleaks del historial sin hallazgos. OpenSpec estricto del cambio y `git diff --check`
  correctos. MLflow/SQLAlchemy emite un aviso de obsolescencia no silenciado.
- Ensayo subprocess de evaluación/recuperación con ambos tipos de modelo, cp1252 estricto,
  rutas con espacios y ficheros LF; una sola inferencia de test sintético entre dos procesos
  sobre el mismo registro. CSV/manifiesto/paquete sintéticos preservados.
- Verificación y límites en [docs/evaluacion-final.md](docs/evaluacion-final.md): macOS arm64
  local, usuario no root; Windows nativo pendiente de Caro, CI/Linux del código nuevo pendiente.
  No se accede al CSV/modelos/MLflow reales, no se elige candidata ni se ejecuta test real.
- #32 sigue incompleta hasta #31, revisión y autorización específica de la única evaluación
  real. No se hacen commits de entrega, push, PR/comentarios ni cambios de tablero.
- Gitleaks separado de los 12 archivos actuales de la entrega (incluidos nuevos), sin hallazgos;
  LF/espacios/enlaces comprobados. No hay CSV real, carpeta models, mlflow.db ni registro final
  en esta rama. 11 de 12 tareas preparatorias completadas: 5.2 queda pendiente exclusivamente
  de la comprobación nativa Windows; no se sustituye por la simulación cp1252.

## 16/12/2026 · Preparación de la evaluación final (#32)

- David pide adelantar #32 sin anticipar decisiones de Caro. Fetch y revisión de dependencias:
  #30/#31 abiertas, #33 y PR #98 ya integradas; nueva rama `feat/32-final-test-evaluation`
  desde `origin/main` en `343d950`. Se preservan las otras ramas y el borrador de #35.
- Se prepara `openspec/changes/evaluate-final-model-once/`: propuesta, contrato, diseño y
  tareas para implementación sintética posterior. No se modifica código ni se declara
  completada #32. Se reutilizarán carga/inferencia de #27 y cálculo común de métricas.
- David elige proponer alarma en recall, precisión, F1 y AUC-ROC si la diferencia absoluta
  train/test supera 0,05. Pendiente revisión de Caro antes del test real; no se elige candidata,
  regla de selección ni umbral. Diferencias firmadas y unidades quedan explícitas.
- El exportador actual interpreta `ictus` como validación: se propone otro experimento para
  test. Reserva local exclusiva y agregados recuperables evitan repetir inferencia por fallos
  de registro dentro del almacén designado, sin prometer un bloqueo global entre equipos.
- No se lee/copia CSV real, carga modelo real, ejecuta entrenamiento, consulta test ni escribe
  MLflow. Pendientes ficha de selección registrada, paquete original, entorno compatible,
  registro/operador acordados y permiso específico para la evaluación irreversible.
- Herramientas documentales disponibles. El lockfile difiere del entorno compartido anterior
  tras incorporar Optuna; no se modifica ese entorno ni se presenta como actualizado.
  Pruebas ejecutables y `task check` completo no ejecutados en esta entrega documental.
- Verificado localmente: OpenSpec estricto válido para el cambio, `task docs:check` correcto,
  enlaces internos de la propuesta comprobados aparte, LF/espacios y `git diff --check`
  correctos. Gitleaks de historial y archivos actuales de esta entrega (incluidos nuevos)
  sin hallazgos; no garantiza ausencia absoluta de secretos. Procedimiento de revisión
  documental en `design.md`, sección `Verification`.
- La auditoría no encuentra automatización de ciclo de tarjetas; #32 figura «In progress»
  pero sigue bloqueada por #31. No se cambia el tablero ni se instala automatización.
- Sin commit, push, PR/comentarios o mutaciones remotas autorizados por esta preparación.

## 16/12/2026 · Preparación de publicación de #73

- David autoriza commit, push y PR hacia `main` con revisión de `carovasq`, tras informar
  de la publicación, notificaciones y persistencia del historial. Se incluye el comentario
  de verificación anunciado; no se autoriza merge ni cierre manual de la issue.
- Fetch previo: `origin/main` sigue en `ecd8add`, sin divergencia con la base local.
  La única PR abierta observada es #79, sin archivos compartidos con esta corrección.
  Alcance de publicación: los cinco archivos de #73, sin incorporar el borrador de #35.
- El diagnóstico de automatización no encuentra la configuración de ciclo de tarjetas
  en `main`; solo existen CI y desbloqueo. No se afirma transición automática a revisión
  ni se modifica el tablero o instala automatización en esta entrega.
- Publicación, CI de la revisión publicada y prueba nativa de Windows pendientes al escribir
  esta entrada. Evidencia local y procedimiento conservados en la guía de EDA.

## 16/12/2026 · Corrección local de finales de línea del EDA (#73)

- Tras buscar en 15 worktrees, ramas, reflogs, stashes y dos notebooks recuperables sin
  encontrar la corrección, se crea `fix/73-eda-line-endings` desde `origin/main` actualizado
  en `ecd8add`. Se preserva el borrador sin publicar de #35; AGY permanece pausado.
- Dos regresiones sintéticas reproducen mediante escritura de texto real la conversión
  a CRLF. Ambas fallan antes de corregir SVG y JSON; pasan después de fijar LF explícito
  en el notebook. Se comprueba que la simulación convierte saltos por defecto y respeta LF.
- Se mantienen `reports/` versionado, hashes de bytes reales, cálculos y privacidad.
  No se modifica `src/eda.py` ni se crea propuesta OpenSpec para este notebook exploratorio.
- Dos ejecuciones aisladas de las fuentes finales con el CSV verificado producen bytes
  idénticos: cuatro SVG sin cambios y JSON distinto solo en la huella del notebook.
  CSV/manifiesto originales intactos; agregados únicamente de train, sin entrenar modelos.
- Se corrige el formato señalado por Ruff y se repite la regeneración/comparación tras ese
  ajuste. `task check` final correcto: **306 tests**, Ruff, ShellCheck, documentación,
  OpenSpec, backlog y Gitleaks del historial sin hallazgos. Entorno macOS arm64 con el
  lockfile compartido; no es una ejecución nativa de Windows ni CI de los cambios nuevos.
- Procedimiento de revisión y comprobación Windows en [docs/eda.md](docs/eda.md#finales-de-línea-reproducibles-73).
  Pendientes publicación autorizada, CI del commit publicado y revisión nativa de Caro.
  No se hacen commits, push, PR ni cambios remotos con esta autorización de implementación.

## 16/12/2026 · Preparación de publicación de la implementación #18

- David autoriza commit, push y PR hacia main con revisión de Caro y comentario de cambios.
  Alcance: ocho archivos propios de #18; no se incluyen el borrador de #35 ni otras entregas.
  Base remota comprobada mediante fetch: `fdc0853`, sin cambios adicionales.
- Verificación previa: `task check` completo correcto con 304 tests, OpenSpec estricto válido
  y Gitleaks del historial/archivos actuales sin hallazgos. El código coincide con el hash
  de la evidencia de la guía. CI del commit que se publique pendiente al escribir.
- La tarea de publicación se mantiene pendiente en esta instantánea hasta comprobar el
  SHA remoto, solicitud de revisión y CI. La aprobación, merge y cierre de #18 siguen
  siendo hechos distintos, no autorizados por la publicación.

## 16/12/2026 · Implementación local de validación cruzada (#18)

- David solicita continuar y terminar la implementación. Tras fetch se crea
  `feat/18-implement-baseline-cv` desde `origin/main` en `fdc0853`, con #76/#77 integradas,
  preservando la rama del plan y el borrador de #35. No hay otras PR abiertas observadas.
- Implementado `src/cross_validation.py`: exactamente el train de load_groups, cinco
  rondas estratificadas, Pipeline nuevo por ronda y funciones comunes de ajuste/evaluación.
  Mediana/escalas solo con cuatro grupos; umbral declarado sin selección, referencia 0,5;
  cinco métricas por ronda y media/desviación poblacional de recall/F1, salida JSON ASCII.
- Pruebas sintéticas en `tests/test_cross_validation.py`, reutilizando el generador del
  baseline: paridad exacta de carga, cobertura y separación de grupos, medianas/escalas
  observadas por ronda, no interferencia de reservas, umbral y cálculos independientes,
  falta de convergencia real alcanzada, error de métrica en tercera ronda y privacidad.
  CLI por subprocess, rutas con espacios, umbral cero, no mutaciones y argumentos shell
  no interpretados. No se usan pacientes reales en tests ni se importan MLflow/TensorFlow.
- TDD observado: fallo por módulo ausente antes del primer código; nueve fallos adicionales
  antes del bucle de cinco rondas; cuatro fallos de CLI/comando antes de implementarlos.
  Después pasan 41 tests nuevos. Se corrigen importaciones y formato señalados por Ruff,
  sin relajar controles de comportamiento.
- Dos ejecuciones reales idénticas, solo con train del CSV verificado; hashes, fechas e
  inodos de CSV/manifiesto intactos. Resultados y procedencia se conservan únicamente en
  [la guía](docs/validacion-cruzada.md#evidencia-local-ejecutada--16122026), con configuración,
  revisión base y hashes de fuentes sin commit. No se persisten pacientes, modelos o MLflow.
- Entorno local macOS arm64, usuario no root; mismo lockfile y herramientas verificados
  antes de implementar. Linux/Windows nativos y CI del código nuevo pendientes. El estado
  remoto es issue abierta/tarjeta Done: no se toma por evidencia de entrega ni se modifica.
- Verificación final local: `task check` completo correcto, **304 tests (41 nuevos)**;
  OpenSpec estricto correcto para el spec publicado y los cuatro cambios activos;
  `git diff --check` limpio. Gitleaks del historial y, por separado, de los ocho archivos
  actuales de la entrega (incluidos nuevos sin commit), sin hallazgos; no garantiza ausencia
  absoluta de secretos. Hash de cross_validation coincide con la evidencia ejecutada.
- Sin commit, push, PR, cambio remoto, archivado o cierre de issue autorizados por esta
  solicitud de implementación. Publicación/CI remoto/revisión de Caro pendientes: tarea 5.2
  no se marca terminada. Los resultados locales no se presentan como CI de este código.

## 15/12/2026 · Ajustes del plan #18 tras la revisión de Caro en #74

- David autoriza reparar el plan a partir del comentario de Caro sobre `9e85491`:
  [revisión](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/pull/74#issuecomment-7739081445).
  Se acepta reutilizar load_groups(...)["train"] y probar identidad exacta de X/y con el
  baseline, en lugar de mantener un cargador paralelo. Selección de filas no equivale a fit.
- Umbral declarable por función/CLI/comando, predeterminado desde THRESHOLD (0,5), único
  en las cinco rondas. No se optimiza en #18; valores de #17 se registran como otra
  configuración y no convierten la CV en evaluación independiente de toda la selección.
- Se aclara que esta CV no registra ejecuciones ni cuenta entre los cinco experimentos
  mínimos: el registro es #27. Las cinco rondas tampoco son cinco experimentos independientes.
- Tareas/documentación indican reemplazar la fila del README por la guía al implementar;
  se corrige el formato de Migration Plan. El archivado del baseline sigue a cargo de Caro,
  fuera de #18. Se conservan median, cinco rondas estratificadas y ajuste dentro de cada una.
- Cambios solo en propuesta, diseño, especificación, tareas y registro. No se implementa
  código ni se publica respuesta, commit o push con esta autorización. La PR sigue en
  revisión, sin aprobación formal observada. `task check` completo correcto: **227 tests
  existentes**, macOS arm64; OpenSpec estricto y `git diff --check` correctos. No son pruebas
  de la CV futura ni CI de esta revisión local sin publicar.
- Después de esos controles, David autoriza commit y push de los cinco documentos, comentario
  de cambios en #74 y revisión de Caro. CI del nuevo commit pendiente al escribir; sin merge.

## 15/12/2026 · Publicación del plan #18 para revisión

- David autoriza commit, push y PR del plan hacia main con revisión de Caro y comentario
  visible. Alcance: propuesta, especificación, diseño, tareas, enlace README y este registro.
  No se entrega la implementación ni se cierra #18: se usará `Refs #18`, no `Closes #18`.
- Base comprobada tras fetch: `1229048`. Verificación local previa: `task check` correcto,
  227 tests existentes y OpenSpec estricto válido. CI del commit que se publique pendiente
  al escribir; no se confunde con los checks del baseline ya integrado. Sin merge autorizado.

## 15/12/2026 · Sincronización de la base y actualización del plan #18

- David autoriza continuar con la actualización de base y plan. Tras fetch, avance directo
  de `feat/18-baseline-cross-validation` desde `5e550a3` hasta `origin/main` en `1229048`.
  Se conserva el borrador local mediante copia de seguridad verificada; el README incorpora
  el enlace propio de #18 junto a la documentación del baseline de Caro, sin sustituirla.
- Propuesta, diseño y tareas reconocen #69 como integrada. Se documenta la interfaz final
  de métricas/probabilidades y se marca la comprobación de dependencia realizada; no cambian
  los requisitos de las cinco rondas. Queda usar el baseline común, no copiarlo.
- Validación posterior en la propia copia de #18: `task check` completo correcto,
  **227 tests de la base**, OpenSpec estricto correcto e importación de la interfaz común
  comprobada. Entorno local existente del mismo lockfile, sin reinstalar dependencias.
  Tareas 1.1/1.2 realizadas; diez restantes, incluida la implementación de CV, pendientes.
- Sin implementación de CV, commit, push o cambios remotos. Los resultados locales no
  equivalen a CI de una entrega de #18, todavía no publicada.

## 15/12/2026 · Comprobación de la integración del baseline para #18

- Tras nuevo fetch, #69 está integrada en `origin/main` como `1229048`; #16 está cerrada.
  La revisión final `4f83ab8` tiene aprobación de David y CI correcto. Esta comprobación
  no publica una revisión adicional ni modifica PRs, asignaciones o estado del tablero.
- Revisión en copia aislada de `1229048`, usando el entorno local cuyo lockfile coincide:
  `task check` correcto, **227 tests**, macOS arm64. La copia de #18 continúa en `5e550a3`
  con su planificación sin commit; no se sincroniza ni mezcla automáticamente el borrador.
- Interfaces comprobadas: build_baseline crea Pipeline sin ajustar, fit_baseline exige
  convergencia, compute_metrics calcula las cinco métricas desde probabilidades;
  positive_probabilities adapta predict_proba o predict de una columna y evaluate los une.
  Configuración para reutilizar: median, balanced, max_iter=1000, semilla 42, umbral 0,5
  fijo con igualdad positiva. No implica seleccionar ese umbral para el modelo final.
- Reproducción local con CSV verificado y manifiesto compartido: ambas imputaciones
  coinciden con la tabla de docs/baseline.md a cuatro decimales. Se ajusta con 3066 filas
  train y se evalúa con 1022 de validación; no se calculan métricas de test. CSV/manifiesto
  conservan hash, fecha e inodo, sin guardar pacientes, modelos o registros de MLflow.
- Conclusión para #18: dependencia técnica integrada e interfaz utilizable sin duplicar
  modelo o métricas. Se mantiene la carga específica de train: load_groups también entrega
  validación externa. Leer el CSV para integridad no equivale a usar test para ajustar/evaluar.
  El plan anterior describe la situación previa; procede actualizarlo y sincronizar la
  base de #18 conservando sus cambios antes de implementar. Sin commit ni publicación nuevos.

## 15/12/2026 · Inicio de planificación de validación cruzada (#18)

- David solicita comenzar #18 y contrastar cambios remotos y acuerdos. Tras fetch se crea
  `feat/18-baseline-cross-validation` desde `origin/main` en `5e550a3`, con #67, #68 y #72
  integradas. Copia separada de trabajo: el borrador sin commit de #35 permanece intacto.
- #18 tiene solo a David como responsable, revisión de Caro y ambos bloqueantes cerrados.
  Estrategia vigente: `median`. PR #69 propone baseline común con balanced, 1000 iteraciones,
  semilla 42 y umbral declarado 0,5; está abierta en `0510de9a`, CI correcto, sin revisión.
  Se identifica como dependencia técnica aunque no figure entre los bloqueantes nativos.
- Plan [cross-validate-logistic-baseline](openspec/changes/archive/2026-12-16-cross-validate-logistic-baseline/proposal.md):
  cinco rondas dentro de train, ajuste independiente de preprocesado/clasificador, cinco
  métricas comunes por ronda y media/desviación poblacional de recall/F1 para stroke=1.
  No se copia el baseline ni se evalúan validación externa/test; implementación tras confirmar
  e integrar su interfaz. No se repiten decisiones de modelo o umbral de otras issues.
- Herramientas disponibles: Python 3.12.11, sklearn 1.9.1, NumPy 2.5.5, pandas 3.1.2,
  pytest 9.2.0, Ruff 0.17.6, task 3.54.0, uv 0.12.19, ShellCheck 0.12.0, Gitleaks 8.30.1
  y Node 26.11.1. No se instalan dependencias ni se preparan recursos clínicos para planificar.
- Project observado en In progress; el diagnóstico de automatización no puede leer la
  configuración personal esperada en main. No se afirma automatización completa ni se
  modifica el tablero, workflows o credenciales para resolverlo dentro de #18.
- Verificación y límites en [design.md](openspec/changes/archive/2026-12-16-cross-validate-logistic-baseline/design.md#verification).
  `task check` completo correcto: **197 tests de la base**, macOS arm64, entorno local
  existente; OpenSpec estricto del nuevo cambio correcto. No son pruebas de una CV ya
  implementada. Sin código nuevo, entrenamiento real, commit, push o PR de esta entrega;
  CI remoto propio pendiente de una eventual publicación autorizada.

## 15/12/2026 · Revisión posterior del acuerdo: median como estrategia vigente

- Tras el acuerdo inicial de `age_tree` publicado en `c8bec80`, David aporta una captura
  atribuida al baseline de Caro en #16 y autoriza cambiar la documentación a `median`.
  Tabla y límites en [la guía](docs/preprocesado.md#estrategia-elegida-para-el-modelado);
  no se duplican sus métricas aquí ni se modifica la entrada histórica anterior.
- Se elige simplicidad ante la ausencia de ventaja observada de `age_tree` en esa tabla.
  No se afirma equivalencia estadística, ahorro medido ni una reproducción independiente.
  Faltan identidad de las ejecuciones y confirmación de las condiciones por Caro en #16.
- Se actualizan acuerdos y guía para #16/#18 y el paquete de la API. El preprocesado se
  ajustará dentro de cada ronda; la API reutilizará mediana y escalas del objeto guardado.
  `age_tree` sigue implementado como alternativa. No se fija el umbral pendiente de #18.
- David autoriza comentario en #68, commit, push y revisión de Caro sobre la misma PR abierta.
  No se modifica #67, el código, datos, configuración remota ni el borrador local de #35.
- Verificación local: `task check` completo correcto, **195 tests**, macOS arm64 con el
  entorno existente sin reinstalar dependencias. CI del nuevo commit pendiente al escribir.

## 15/12/2026 · Elección explícita de age_tree para el modelado

- David solicita registrar la elección de `age_tree` para evitar dudas al comenzar #16.
  Se actualiza la fuente de acuerdos y se enlaza el procedimiento en la guía de preprocesado.
  No se atribuye una aprobación adicional a Caro o Juan Carlos ni una mejora de ictus medida.
- #16/#18 usarán el constructor con estrategia explícita. En validación cruzada el ajuste
  ocurre dentro de cada ronda; el paquete conservado se ajusta con todo train y la API
  reutiliza ese objeto sin reajuste. Los respaldos ya contratados se mantienen.
- Cambio documental separado en `docs/18-age-tree-agreement`, desde `origin/main` en
  `b5a210c`, tras fetch. Se preserva sin cambios el borrador local de #35 en su rama.
- Parámetros de regresión logística y umbral siguen por coordinar con Caro. No se ejecutan
  modelos ni se modifica el código, el valor predeterminado del constructor o los datos.
- Procedimiento de comprobación: [guía](docs/preprocesado.md#estrategia-elegida-para-el-modelado).
  `task check` completo correcto: **195 tests**, con el entorno local existente y sin
  reinstalar dependencias; documentación, OpenSpec y análisis del historial correctos.
  macOS arm64; no equivale a CI remoto. David autoriza commit y push de los tres documentos;
  no hay PR abierta pertinente y no se autoriza su creación ni merge en esta operación.

## 09–10/12/2026 · Reserva reproducible (#14)

- Decisión: una partición estratificada persistida, no un reparto diferente por experimento.
  Se priorizaron más positivos en validación y test frente a una mayor muestra de entrenamiento.
- Identidad del CSV, configuración y pertenencias se verifican al cargar el manifiesto;
  no se transforma el dato original ni se elige una semilla mirando resultados de test.
- Evidencia inicial: 3066/1022/1022 filas, con 149/50/50 ictus registrados. Repetir el comando
  no cambia contenido ni fecha del manifiesto. Son controles de estratificación, no predicciones.
- La revisión inicial `1a434ae` pasó 66 tests locales y el
  [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48497027161).
  Las pruebas de permisos locales corresponden a macOS arm64, usuario no root; no a Windows.
- Reproducción y límites: [docs/particion.md](docs/particion.md).

## 10/12/2026 · Respuesta técnica a revisión de #64

- Se retira la importación directa innecesaria de NumPy en la partición; se usan listas,
  sin añadir dependencias ni modificar el lockfile compartido.
- Se conservan controles de enteros: `42.0 == 42` no significa que ambos sean enteros.
- El test de redondeo documenta el segundo reparto de las 12 filas restantes; la antigua
  expresión elevaba 3,0000000000000004 a 4. La regresión no depende de que 15 × 0,2 sea inexacto.
- La carrera de publicación del test es simulada, no una prueba de concurrencia real.
  La escritura sin reemplazo se conserva; los sistemas sin enlaces duros fallan sin sobrescribir.
- Se sustituye el diario operativo por este registro. La evidencia anterior permanece en
  [el historial publicado](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/blob/1a434ae/PROJECT_LOG.md).
  Las decisiones de uso de agentes se remiten a [acuerdos](docs/agents/acuerdos.md).
- Verificación local posterior: `task check` completo correcto, **69 tests**; incluye
  regresiones de metadatos decimales y error de enlaces duros no soportados (simulado,
  con publicación alcanzada). Gitleaks del historial y cambios preparados, sin hallazgos.
  No equivale al CI de una revisión nueva todavía no publicada ni a aprobación humana.

## 10/12/2026 · EDA e hipótesis (#8, #9 y #10)

- El EDA usa entrenamiento y reutiliza la reserva de #14. No imputa, entrena ni evalúa modelos.
  Las cifras y su interpretación se conservan en [docs/eda.md](docs/eda.md) y el resumen agregado.
- H-IMC-01 propone contrastar mediana general con grupos de edad; no es una mejora demostrada.
  Se formalizará en #12, con ajuste solo en entrenamiento y selección posterior en validación.
- La revisión inicial `f2ee687` pasó 72 tests locales y el
  [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48513824733).
- Revisión #65: añadir oráculos numéricos independientes, detectar resultados versionados
  desactualizados y suprimir desgloses sensibles, sin eliminar pacientes de entrenamiento.
- Ocultar solo la tasa de una categoría de un paciente no impide deducir su resultado por resta:
  cuando hay una categoría con menos de cinco, se omite el desglose de ictus de toda esa variable.
  Esta reducción de detalle no constituye una garantía general de anonimato.
- La evidencia operativa anterior permanece en
  [el historial](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/blob/f2ee687/PROJECT_LOG.md).
- #8 se reabrió con autorización de David. Los arreglos locales no cambian aprobación ni
  integración de #64/#65; esas etapas deben verificarse sobre la revisión publicada.
- Verificación local de la rama EDA tras los arreglos: `task check` completo, **80 tests**;
  Gitleaks del historial y cambios preparados, sin hallazgos. El test de privacidad falló
  antes del ajuste y el control de vigencia detectó el notebook sin resultados regenerados.
  Tras regenerar, pasan ambos. La figura revisada es legible y no publica el desglose sensible.
- Sin cambiar datos ni reservas: las pertenencias de la versión con listas coinciden con
  el manifiesto original; mediana, nulos, recuentos y correlaciones permanecen idénticos.

## 10/12/2026 · Reserva compartida y carga entre versiones (#14)

- David acepta la propuesta de Carolay: compartir solo el manifiesto de posiciones y
  permitir su lectura con otra versión de scikit-learn mediante aviso. La versión sigue
  registrando el entorno de generación; identidad, configuración e índices se validan antes
  del aviso. Esto no certifica compatibilidad de entrenamiento entre versiones.
- Se conserva la reserva existente, sin regeneración: SHA256
  `db4867b1a59dd43d96736815eec1223f5130b981ca6a3e48a46216fa75a4691a`, idéntico al registrado
  en los artefactos publicados de #65. Dos ejecuciones de `task data:split` conservan bytes,
  fecha e inodo, con 3066/1022/1022 filas. CSV intacto y excluido de Git.
- Regresión reproducida antes de corregir: cinco casos fallan por el rechazo de versión,
  incluida la comprobación de que un índice corrupto debe rechazarse por su propio motivo.
  Tras corregir pasan; se simulan versiones distintas, no se instalan versiones alternativas.
  Otra regresión demuestra que la regla anterior de Git excluía también el manifiesto.
- Verificación local: `task check` completo correcto, **83 tests**, macOS arm64, UID 501.
  La nueva política de Git permite solo el manifiesto y excluye CSV, otros JSON y temporales.
  No se ejecutan entrenamiento ni evaluación de test, ni se cambian dependencias o #65.
- Gitleaks sin hallazgos en el historial y en una copia de los 14 archivos de la corrección,
  incluidos cambios sin commit y el manifiesto, sin copiar el CSV. No es una garantía de
  ausencia absoluta de secretos ni un escaneo de cambios preparados para commit.
- Esta corrección no está publicada ni tiene CI propio todavía. Continúa pendiente de
  revisión humana; no se ha fusionado #64. Procedimiento: [guía](docs/particion.md).

## 10/12/2026 · Plan de corrección del EDA (#65)

- Alcance aprobado por David: UTF-8 explícito, límite de publicación de 30 pacientes,
  sin extremos de edad, dependencias directas y un ejecutor Python compartido por comando
  y pruebas. Los cálculos siguen en el notebook; no se amplía al preprocesado #12/#13.
- Incorporación local de #64 `e0156d3` iniciada sin commit, conservando ambas aportaciones
  en los conflictos de README y este registro. No hay conflictos pendientes, pero la
  combinación aún no es un commit ni equivale a integrar #64 en `main`.
- Entorno local preparado con `uv sync --frozen`. Pasan **94 tests** del estado combinado
  previo a las correcciones; esto no verifica todavía el fallo de Windows ni la política nueva.
  El primer `task check` se detuvo en la propuesta aún vacía; tras completar sus artefactos,
  `openspec validate --all --strict --no-interactive` pasa para las dos propuestas.
- Plan: [harden-eda-execution](openspec/changes/archive/2026-12-16-harden-eda-execution/proposal.md), con
  especificación, diseño y tareas pendientes. Todavía no se modifica el ejecutor ni el
  notebook, no se regeneran informes ni se llama a AGY. Sin commit, push ni cambios de PR.

## 10/12/2026 · Ejecutor único y correcciones del EDA (#65)

- Publicado primero `7b61345`: sincronización de #64 y plan OpenSpec, con revisión
  solicitada a Juan Carlos. Su [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48664306272)
  terminó correctamente. Esa revisión contiene el plan, no la implementación descrita aquí.
- Después se implementa localmente `src.eda.run_notebook`, única ejecución de celdas
  compartida por comando y pruebas. El notebook conserva los cálculos y no guarda salidas.
- Reproducidos antes del arreglo: huella distinta con lectura cp1252 y JSON escrito con
  bytes no UTF-8; recuentos de grupos pequeños y extremos de edad publicados; octavo eje
  oculto; cambio de ejecutor no detectado por el control de procedencia. Las regresiones
  pasan tras corregir cada mecanismo, con entradas válidas y datos sintéticos.
- Política aceptada por David para revisión del equipo: límite único de 30 y supresión del desglose
  de ictus de toda variable
  con grupos menores, sin mínimos/máximos laborales y sin mediana bajo 30. No se eliminan
  pacientes ni se promete anonimato; el historial y copias anteriores pueden conservar datos.
- NumPy y Matplotlib pasan a ser dependencias directas. uv conserva todas las versiones
  resueltas; también ajusta automáticamente la revisión de formato del lockfile de 5 a 3.
- Dos ejecuciones finales producen JSON y cuatro SVG idénticos. CSV y manifiesto conservan
  bytes, fecha e inodo; se mantienen 3066 pacientes, 149 ictus registrados, 139 IMC ausentes,
  mediana IMC 28,1 y las correlaciones anteriores. El CSV local es una copia verificada de
  solo lectura. Las figuras se revisan visualmente mediante PNG de los mismos objetos.
- `task check` local completo correcto: **105 tests**, incluidos 22 del ejecutor/EDA,
  en macOS arm64, usuario no root. La simulación cp1252 pasa; Windows nativo sigue pendiente.
  Gitleaks del historial y archivos de la corrección, incluidos los nuevos y sin CSV,
  sin hallazgos; no garantiza ausencia absoluta de secretos.
- Esta implementación queda sin commit ni push y no tiene CI propio. No se fusiona #64/#65
  ni se implementan #12/#13. Verificación y límites: [docs/eda.md](docs/eda.md).

## 11/12/2026 · Comprobación del origen del manifiesto (#14)

- El test del manifiesto compartido compara ahora su huella de CSV con la definición
  predeterminada de `scripts/data-fetch.sh`, sin duplicar esa constante ni necesitar el CSV.
- La regresión parte del manifiesto válido y simula únicamente una huella diferente de
  64 caracteres. Antes del ajuste no se rechazaba; después se detecta por el motivo esperado.
  La simulación no escribe el manifiesto real ni cambia las pertenencias.
- Se resumen los acuerdos sin estado de publicación de PR, quedando 56 de 60 líneas.
  Los créditos de esta entrega se concentran en la guía de partición, este registro y el
  historial; se conservan los créditos generales del equipo en el README.
- Verificación local: `task check` completo correcto, **84 tests**; tres casos específicos
  de manifiesto compartido correctos. Entorno macOS arm64, usuario no root. La guía recoge
  la comprobación sin CSV y sus efectos locales.
- Gitleaks sin hallazgos en historial y en los diez archivos de la corrección, sin copiar
  el CSV; no garantiza ausencia absoluta de secretos. Validación OpenSpec estricta correcta.
- Pendientes la confirmación de Juan Carlos y la aprobación formal. Estos ajustes aún no
  están publicados ni tienen CI propio. No se modifica la implementación local de #65.

## 11/12/2026 · Integración de la base y entrega de las correcciones (#65)

- Se conserva la implementación en `076109e` antes de incorporar `origin/main`, sin stash,
  descartes ni reescritura de historia. La base `4e6252f` ya contiene la integración humana de
  #64; no se realiza merge de la PR #65 ni se modifica `main`.
- Conflictos resueltos: README conserva los créditos generales de `main` y elimina el cierre
  individual; este registro conserva ambas entradas. La atribución del EDA sigue en su guía,
  notebook, este registro y commits, sin cierres repetidos en los documentos OpenSpec.
- La política de publicación se registra como propuesta pendiente de acuerdo del equipo,
  no como aprobación unánime. La guía explica su coste: se omite todo el desglose de ictus
  por trabajo debido a los siete casos de `Never_worked`. Se mantienen los tamaños de grupo
  y no se une esa categoría con `children` ni se implementa una regla de #12.
- Dos ejecuciones posteriores a la sincronización producen artefactos idénticos y conservan
  bytes, fecha e inodo del CSV y manifiesto. Las cifras generales, correlaciones, agregados
  permitidos y huellas de las cuatro figuras coinciden con la implementación previa; solo
  se actualiza la huella de las fuentes del notebook por las aclaraciones de texto.
- Verificación local completa: `task check` correcto, **106 tests**; OpenSpec estricto correcto,
  macOS arm64, usuario no root. La simulación cp1252 pasa; Windows nativo sigue pendiente.
- Publicación y nueva solicitud de revisión a Juan Carlos autorizadas. Los resultados locales
  no se presentan como CI de la revisión final hasta comprobar su ejecución remota.

## 11/12/2026 · Contrato de preprocesado (#12, parte de #11)

- Rama `feat/12-preprocessing-contract` actualizada mediante avance directo a `fd53959`,
  con #64/#65 ya integradas. Sin cambios en `main`, CSV, reserva o informes del EDA.
- Plan: [define-preprocessing-contract](openspec/changes/archive/2026-12-16-define-preprocessing-contract/proposal.md).
  Incluye especificación, diseño y tareas futuras de #13; no existe aún implementación.
- Decisiones de David: catálogo explícito con representación de categorías válidas aunque
  no aparezcan en train, rechazo de valores ajenos y dos variantes de imputación de IMC.
  Para la variante por edad pide descubrir grupos por semejanza de IMC, no fijar cumpleaños.
- Fuente comprobada: metadatos de Kaggle/fedesoriano, versión 1. Se documenta `Govt_jov`
  en la descripción frente a `Govt_job` en entrenamiento; no se consultan categorías de
  validación/test para completar el catálogo ni se corrigen datos silenciosamente.
- Propuesta técnica: mediana general y árbol pequeño de edad para medianas por intervalos,
  con comparación interna de IMC ocultados solo en train. Parámetros para revisión, no
  aprobación de equipo ni evidencia de que los grupos mejoren la clasificación de ictus.
- Verificación local: OpenSpec estricto correcto para este cambio; `task check` completo
  correcto con **106 tests existentes**, macOS arm64, Python 3.12.11, pandas 3.1.2 y
  scikit-learn 1.9.1. No son tests de un preprocesado ya implementado. Gitleaks del historial
  y, por separado, de los contenidos actuales de los siete archivos de la entrega (incluidos
  nuevos y sin commit), sin hallazgos. No garantiza ausencia absoluta de secretos.
- Procedimiento numerado, efectos y fallos en
  [design.md · Verification](openspec/changes/archive/2026-12-16-define-preprocessing-contract/design.md#verification).
  Preparación sin búsqueda real de intervalos, entrenamiento de clasificadores, evaluación
  del test o llamadas a AGY. CI de esta entrega aún pendiente en el momento de escribirla.
- Pendientes: revisión de Caro y co-revisión de Juan Carlos; implementar #13 en su rama
  tras el contrato. #11 requiere además integración y archivado, no se declara terminada.
- David autoriza commit y push de #12 y envío a revisión de Juan Carlos mediante PR a
  `main`. No autoriza merge ni cierre directo de issues; no se cambia el revisor consumidor
  indicado en #12. La publicación y sus checks se verificarán sobre el commit resultante.

## 11/12/2026 · Implementación local del preprocesado (#13)

- #66 aprobada por Juan Carlos e integrada en `c583501`; #12 cerrada. Se crea desde esa
  base `feat/13-patient-preprocessing`, sin modificar la rama anterior ni `main`.
- Implementado [src/preprocess.py](src/preprocess.py): catálogo único, validación de diez
  predictores, `id` excluido, `stroke` rechazado, mediana y variante por edad, indicador
  permanente de ausencia y salida común de 22 columnas `float32`. Ajuste/transformación
  separados y objeto clonable/serializable sin filas originales.
- Pruebas [tests/test_preprocess.py](tests/test_preprocess.py): oráculos numéricos de
  mediana, escala y MAE; centinelas en reserva sintética; categorías válidas no observadas;
  exclusión del IMC ocultado de su propio ajuste; soporte, cortes, respaldos, clonación y
  restauración propia. Todo fixture y ejemplo automatizado usa pacientes inventados.
- TDD observado: tras corregir una importación del propio test, falla por módulo inexistente;
  luego pasan las pruebas del método general. Seis casos de edad alcanzan la variante aún
  no implementada y fallan; pasan al añadir búsqueda y respaldos. La revisión numérica
  reproduce una varianza infinita que se aceptaba y añade su regresión antes de corregirla.
- Validación local completa: `task check` correcto con **191 tests, 85 de preprocesado**;
  OpenSpec estricto correcto para las tres propuestas. Ejemplo de la guía ejecutado
  literalmente: mediana `[30,30]` frente a grupos `[20,40]`, siempre salida `(2,22)`.
  Entorno: macOS arm64, UID 501, Python 3.12.11, pandas 3.1.2 y scikit-learn 1.9.1.
- Comprobación real adicional, sin clasificador: seleccionar solo entrenamiento antes de
  convertir tipos y ajustar ambas variantes. Se transforman **3066 filas**, con **2927 IMC
  conocidos**, a 22 columnas; mediana general **28,1 kg/m²**. No se evalúa ictus ni se
  consultan predictores de validación/test para ajustar o seleccionar grupos.
- Diagnóstico de selección, cinco pliegues internos de entrenamiento, semilla 42:
  MAE de referencia **6,0561667 kg/m²**; candidatos de hasta 2/3/4/5 grupos,
  **5,1807995 / 5,0722070 / 5,0597198 / 5,0300137 kg/m²**. Gana el máximo de cinco
  dentro de esta búsqueda acotada, no entre todos los agrupamientos posibles. No es una
  evaluación independiente ni evidencia de mayor recall o validez clínica.

  | Intervalo de edad aprendido | Mediana de IMC (kg/m²) | IMC conocidos de train |
  |---|---:|---:|
  | hasta 10,5 incluido | 18,4 | 309 |
  | mayor que 10,5 y hasta 14,5 | 22,6 | 97 |
  | mayor que 14,5 y hasta 27,5 | 25,4 | 404 |
  | mayor que 27,5 y hasta 73,5 | 30,2 | 1823 |
  | mayor que 73,5 | 28,25 | 294 |

- Esta tabla es una instantánea del ajuste, no configuración manual. Procedencia: CSV
  aprobado por la definición de `scripts/data-fetch.sh`, manifiesto compartido existente,
  base `c583501` y SHA256 del código ejecutado `src/preprocess.py`:
  `ce770e3319d86d92fbd8835e017715e73d43118b5e3cc2f2d23b6a2c360b68f3`.
  No se persistieron modelos, filas o predicciones. La ausencia real de IMC puede seguir
  otro mecanismo que los valores conocidos ocultados en la comparación.
- Integridad: CSV aprobado por hash; CSV y manifiesto conservan hash, fecha e inodo tanto
  durante `task check` como durante el ajuste real. Sin cambios en dependencias, ejecutor,
  partición, notebook, informes EDA, Taskfile o entregables de modelado/API.
- Procedimiento numerado, ejemplo, efectos locales y fallos: [docs/preprocesado.md](docs/preprocesado.md).
  Gitleaks del historial y, por separado, de los contenidos actuales de los seis archivos
  nuevos/modificados sin hallazgos; no garantiza ausencia absoluta de secretos.
- Sin AGY, commit, push, PR, cambios de tarjetas, merge ni archivado. No hay CI de esta
  revisión local; Windows y Linux nativos no verificados. Quedan revisión de Caro, adopción
  por consumidores en sus propias issues, publicación autorizada e integración/archivado.

## 12/12/2026 · Preparación de revisión de #13

- David autoriza commit y push de esta entrega y PR a `main` con revisión de Caro
  (`carovasq`). Base remota comprobada mediante fetch: `c583501`, sin cambios nuevos.
- Se conserva la implementación y la evidencia del 11/12; no se repite la búsqueda real
  para escoger otros intervalos ni se consulta el test. La comprobación previa a publicar
  repetirá la puerta local y el análisis de secretos del cambio preparado.
- CI del commit resultante y revisión humana pendientes al escribir esta entrada.
  No se autoriza merge ni cierre directo de issues; #11 sigue pendiente de integración
  y archivado. No se modifica la configuración o las tarjetas del Project.

## 15/12/2026 · Aclaraciones de diagnóstico y advertencias (#13, PR #67)

- Sobre `3b2741e`, se distingue el máximo elegido de los grupos utilizados mediante
  `bmi_search_["effective_group_count"]`: 1 para la mediana general o el número de intervalos
  del ajuste final. Si un candidato por edad termina en una sola hoja, el motivo indica
  «reajuste final sin división». No cambian selección, cortes, medianas ni transformación.
- Regresión reproducida antes de corregir: selección simulada de un máximo de cinco y
  reajuste real con edades constantes que solo aprende un grupo, pero registraba «menor MAE
  interno». También se cubren dos grupos reales frente al máximo de cinco y los respaldos
  de mediana, con comprobación independiente de los valores imputados esperados.
- Advertencias: el ejemplo aislado de Python muestra una sola para tres emisiones repetidas;
  el preprocesador real mostró tres en este entorno. Se corrige la expectativa de la prueba,
  no el código de producción: la visibilidad depende de filtros y cambios de bibliotecas,
  no sirve para contar consultas. Captura explícita por transformación comprobada.
- La guía explica los campos, los filtros y una comprobación dirigida de cuatro casos.
  Su ejemplo sintético completo sigue produciendo `median (2, 22) [30.0, 30.0]` y
  `age_tree (2, 22) [20.0, 40.0]`, ejecutado literalmente sin CSV ni servicios.
- Verificación local: **89 tests de preprocesado, 195 totales**, `task check` completo y
  OpenSpec estricto correctos. macOS arm64, UID 501, Python 3.12.11; no equivale a Windows
  ni Linux nativos. No se repite la búsqueda con pacientes reales ni se toca la reserva,
  EDA, dependencias o los consumidores de #20/#27/#36.
- Gitleaks sin hallazgos en el historial y en los seis archivos modificados, analizados
  por separado sin copiar CSV ni archivos personales; no garantiza ausencia de secretos.
- Cambios todavía locales, sin commit ni push. El CI de la revisión publicada anterior
  no verifica esta corrección; su revisión e integración siguen pendientes.
