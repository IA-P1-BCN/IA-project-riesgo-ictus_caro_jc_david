# Evaluación final del paquete (#32)

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Preparación y fuentes de verdad

Esta entrega prepara y ensaya el evaluador solo con datos sintéticos. El test real se evaluó
una sola vez el 17/12/2026: ver [Resultado de la evaluación real](#resultado-de-la-evaluación-real). #31 ya está integrada mediante #99 (`ae15bd7`): Caro eligió `red-optuna` y fijó
la regla en README mediante `f274e2f`. La referencia publicada del paquete es
`2026-12-16-red-optuna-4c5e184c`, umbral declarado 0,5137; el valor usado por el evaluador
se leerá del `config.json` original, no de esta transcripción. Una comprobación técnica
correcta no sustituye la revisión de Caro ni autoriza consultar el test.

La tarea delega los valores por omisión de CSV/manifiesto en los argumentos de Python,
importados de `src/split.py`; no mantiene otra copia de esas rutas en el YAML.

La ficha concreta está en [reports/final_selection.json](../reports/final_selection.json).
Enlaza la decisión de #31 con el paquete publicado por #100 y el Run ID aportado por Juan
Carlos en #102: `4c5e184c6a2143b8a59748a8ba095a84`. Este es el ID del entrenamiento,
no el de la futura evaluación. La ficha quedó registrada en `8ab75fd`; `preflight` comprueba
su identidad en Git y rechaza cambios sin registrar. No se omite esa comprobación para ejecutar.

`src/final_evaluation.py:preflight(selection_path, package_path)` comprueba una ficha JSON
registrada en Git y los bytes del paquete. No abre CSV ni ejecuta inferencia o MLflow.
Solo se cargan paquetes originales propios de procedencia conocida: pickle ejecuta código.
Ante versiones de librerías diferentes, restaurar el entorno original, no reentrenar.

La ficha tiene exactamente estos campos, sin datos de pacientes ni rutas personales:

- `schema_version`: 1.
- `decision_commit`: SHA completo del commit con la regla de #31 en README.
- `source_run_id`: identificador de 32 caracteres hexadecimales del entrenamiento original.
- `package_version`: versión de `config.json`.
- `package_files_sha256`: huellas de `config.json`, `preprocessor.pkl` y `model.pkl` o
  `model.keras`. Se comprueban antes de deserializar; el equipo debe acreditar su procedencia.
- `alarm_metrics`: `["recall", "precision", "f1", "roc_auc"]`; `alarm_limit`: 0.05;
  `gap_definition`: `train_minus_test`; `alarm_comparison`: `absolute_strictly_greater`.

La ficha debe estar registrada después del commit de decisión y coincidir byte a byte con
Git. El umbral y las métricas de validación solo se leen de `config.json`, sin duplicarlos
en la ficha. Las comprobaciones de Git prueban trazabilidad, no que la regla sea adecuada ni
que el equipo haya aprobado #31: ambas requieren revisión humana antes del test real.

## Datos de evaluación

El evaluador reutiliza `load_split` y `partition_identity`: exige el CSV y las posiciones
exactas con que se entrenó el paquete. No crea otro reparto. Comprueba también el hash de
los bytes utilizados para construir la tabla, por si el archivo cambia durante la lectura.
Selecciona train y test por posiciones ordenadas, sin validación ni remuestreo; pasa solo
los diez predictores a la inferencia. Se lee el CSV completo para comprobar identidad, y
el validador de la partición comprueba etiquetas de los tres grupos. Esto no es una barrera
física de acceso al test: la protección consiste en no evaluarlo antes del permiso específico.

`predict(package, X)` recibe los diez predictores con tipos numéricos interpretados solo
después de seleccionar cada grupo. Usa el preprocesador ya ajustado del paquete para crear
sus entradas internas. `compute_metrics` recibe las probabilidades, las categorías reales y
el umbral del paquete; el evaluador no entrena, busca umbrales ni modifica el paquete.

## Resultados y alarmas

Para cada grupo se conservan `metrics`, `n_samples` y `n_positives`. `metrics` contiene
recall, precisión, F1, AUC-ROC y umbral. La matriz de test presenta categorías **reales por
filas y predichas por columnas**, en orden 0 (sin antecedentes) y 1 (con antecedentes).
No se guardan etiquetas, predicciones ni probabilidades individuales.

La diferencia es siempre **train menos test**, sobre el mismo modelo y umbral. La alarma
propuesta por David y confirmada por Caro al revisar `8ab75fd` se activa por cada medida cuya diferencia
absoluta supere 0,05; el umbral no se compara. La resta decimal de los valores completos evita
falsas alarmas en la frontera sin redondear las métricas. Recall train 0,90 y test 0,84 son
6 puntos porcentuales menos en test. Para AUC se informa una diferencia de AUC, no porcentaje
de pacientes. Una mejora de test mayor de 0,05 también se avisa indicando la dirección.
Una alarma exige explicación: nunca autoriza reajustar el modelo mirando el test.

## Reserva y evidencia local

La evaluación crea exclusivamente un directorio por hash de CSV/índices dentro del registro
designado (`.final-evaluation/`, ignorado por Git). Dos procesos que usan ese mismo registro
no pueden consumir la reserva a la vez. Cambiar nombre, ejecución o modelo no habilita otra
evaluación. Esta protección es **local**, no impide usar otro ordenador, carpeta o programa:
el equipo debe acordar un único operador y registro. No existe una opción para forzar repetición.

`receipt.json` conserva el estado; `result.json` guarda solo agregados y procedencia, incluyendo
huellas de las fuentes ejecutadas si todavía no tienen commit propio. Se escriben con
temporales en el mismo directorio, reemplazo atómico, UTF-8 y LF. Una reserva vacía, corrupta
o incompleta bloquea otro intento: conservarla y revisar lo sucedido. No borrar el registro
para conseguir que el programa vuelva a ejecutar el test. La escritura atómica no equivale
a una transacción distribuida ni garantiza recuperación ante cualquier fallo físico del disco.

## Registro final y recuperación

Los agregados se conservan antes de enviarlos a una sola ejecución en **`ictus-final-test`**.
`ictus` y `reports/experimentos.csv` siguen siendo evidencia de validación. El paquete original
conserva sus métricas de validación, sin sobrescribirlas con test. La ejecución final guarda
las cinco métricas de test, las cuatro `train_<medida>`, las cuatro `gap_<medida>`, procedencia
y `result.json` como artefacto. El autor se indica mediante `ICTUS_AUTHOR`.

`publish_saved_result(state_path, tracking_uri=...)` completa únicamente el registro desde
los agregados: no vuelve a leer CSV, cargar modelos o predecir. Comprueba el hash del resultado,
el almacén designado, los valores ya enviados y el identificador de ejecución del recibo.
Si una métrica ya enviada difiere, se detiene sin corregirla silenciosamente. Si ya terminó,
verifica la evidencia sin añadir otra ejecución ni repetir las métricas.

Una caída entre crear una ejecución y guardar su identificador es **incierta**: detenerse y
conciliar manualmente con MLflow, sin crear otra ejecución. Un bloqueo de publicación que
queda tras terminar abruptamente el proceso también requiere revisión humana. No cambiar
el almacén para sortear un error: el recibo lo identifica por hash, sin publicar rutas locales.

## Comando y permisos

`task model:evaluate-final SELECTION=<ficha-registrada>` usa `MODEL_PACKAGE_DIR` y ejecuta
solo preparación (`preflight`): no abre CSV, infiere ni crea registros. Puede deserializar
el paquete propio, por lo que verificar origen y hashes de la ficha antes de usarlo.

La implementación distingue estos modos; **no ejecutar `evaluate` con datos reales ahora**:

- `MODE=evaluate CONFIRM_TEST=1`, con `SELECTION`, `CSV`, `MANIFEST`, `STATE_DIR` y
  `TRACKING_URI` explícitos: consume la reserva y registra agregados. El indicador no prueba
  autorización: la persona debe obtenerla antes, junto al cierre de #31 y la revisión de Caro.
- `MODE=publish STATE=<directorio-del-recibo> TRACKING_URI=<almacén-original>`: solo recupera
  una publicación; escribe en MLflow, pero no carga un paquete ni lee CSV o infiere.

Las funciones equivalentes son `evaluate_final(...)` y `publish_saved_result(...)`, en
`src/final_evaluation.py`. La CLI emite JSON ASCII y oculta excepciones de librerías para
no mostrar valores de pacientes, rutas ni credenciales. Ante error, conservar recibo y resultado
y pedir revisión técnica; no insistir con otro modelo ni registro.

## Verificación segura de esta entrega

1. **Versión:** rama `feat/32-final-test-evaluation`, actualizada sobre `9e93137`; antes de publicación,
   se verifica el contenido local de esta rama. `git status --short --branch` solo lee estado.
   No utilizar una versión antigua de la rama ni descartar cambios propios para cambiar a ella.
2. **Requisitos:** Python 3.12, Git, uv, Task y herramientas del README. `uv sync --frozen`
   instala el entorno local de este lockfile (puede descargar paquetes), sin modificar otros
   entornos ni iniciar MLflow. Los ensayos no necesitan CSV, paquete ni MLflow reales.
3. **Pruebas sintéticas:** `uv run pytest -q tests/test_final_evaluation.py`.
   Esperado: todos los casos correctos. Genera 400 pacientes ficticios, crea particiones y
   modelos diminutos en temporales, así como una historia Git temporal con identidad ficticia
   para probar la decisión registrada. No crea commits en esta rama ni toca las bases del equipo.
   Entrena los modelos **del fixture** antes del ensayo; el evaluador solo infiere.
4. **Ensayo por comando:**
   `uv run pytest -q tests/test_final_evaluation.py -k complete_cli_synthetic`.
   Esperado: dos casos correctos, uno scikit-learn y otro Keras. Invoca `evaluate` y `publish`
   con CSV, paquete, registro y SQLite temporales; comprueba el mismo ID de ejecución y umbral.
   Escribe solamente en esos temporales/cachés locales, sin servicios compartidos ni red de MLflow.
5. **Reserva y fallos:**
   `uv run pytest -q tests/test_final_evaluation.py -k 'two_processes or retry or failure or receipt'`.
   Esperado: solo un proceso alcanza inferencia de test sintético; los fallos no habilitan
   repetirla. Si falla, conservar la salida: no relajar el control para conseguir verde.
6. **Portabilidad:** `uv run pytest -q tests/test_portabilidad.py` y `task docs:check`.
   La suite del evaluador ejecuta también la CLI con `PYTHONIOENCODING=cp1252:strict`, rutas
   con espacios y ficheros UTF-8/LF. Caro verificó la base `8ab75fd` en **Windows nativo**;
   los cambios posteriores se distinguen de esa evidencia. No usar la evaluación real como
   ensayo de Windows. Regresión del ajuste de Git:
   `uv run pytest -q tests/test_final_evaluation.py -k binary_git_show` → tres casos correctos:
   errores de Git uniformes sin detalles internos y comparación exacta que rechaza un salto
   de línea añadido. Solo utiliza fixtures sintéticos/temporales, sin modelo o CSV reales.
7. **Integración:** `task check` valida todo el proyecto con sus fixtures. No ejecuta la
   evaluación final real ni autoriza publicación. OpenSpec estricto:
   `npx -y @fission-ai/openspec@2.3.0 validate evaluate-final-model-once --strict --no-interactive`.
   Puede descargar la herramienta si falta en caché; no envía datos del modelo o de pacientes.
8. **Si algo falla:** detenerse y distinguir errores de instalación/configuración, de datos
   sintéticos y del evaluador. Guardar la evidencia sin copiar secretos ni filas. Ante una
   reserva real iniciada, no borrar archivos ni reintentar inferencia: revisión humana primero.

## Relevo antes de la evaluación real

Ya ejecutada (ver resultado arriba). Requería #31 integrada, revisión de Caro de la alarma/selección,
paquete original verificado, ficha registrada después de la decisión, entorno compatible,
autor `ICTUS_AUTHOR`, operador y registro/almacén únicos acordados. Restaurar el paquete no es
reentrenarlo. Comprobar previamente costes y destino si se propone MLflow remoto: no se ha
verificado ese servicio en estos ensayos.

La persona debe autorizar específicamente la consulta del test y sus escrituras concretas
después de conocer esos destinos. El resultado del test no puede «desverse»: ni eliminar una
ejecución ni restaurar archivos hace que vuelva a ser una reserva independiente. La opción de
confirmación del programa es una barrera contra accidentes, no acredita permisos o aprobación.

### Paquete y procedencia recibidos

La falta de paquete observada el 16/12 se resolvió mediante #100, integrada en `fef3bc1`:
los tres archivos de `models/2026-12-16-red-optuna-4c5e184c/` están versionados mediante
una excepción explícita en `.gitignore`. #102, integrada en `9e93137`, documenta el ID
completo del entrenamiento, declarado por su autor Juan Carlos. No se ha consultado su
base MLflow original; los hashes y la coherencia con la evidencia publicada sí se verifican.

Se han comprobado hashes, carga compatible con el entorno y coincidencia de identidad de
la partición declarada con el manifiesto compartido. El paquete produce una respuesta para
tres pacientes inventados sin modificar sus archivos; esto no es una evaluación de test.
La ficha contiene solo metadatos y ya está registrada. Caro aprobó `8ab75fd` y verificó esa
revisión en Windows; son comprobaciones de #103, no resultados heredados de #99, #100 o #102.

La mejora de procedencia automática #101 quedó cerrada como no planificada por tiempo.
No se añade `provenance.json` ni se altera el paquete para esa mejora dentro de #32.

### Destinos propuestos para la única ejecución real

Pendientes de acuerdo y autorización: `CSV=<ruta local del archivo verificado>`, ya existente
fuera de este worktree, en solo lectura; manifiesto y paquete versionados de esta rama.
La ruta concreta se confirma con el operador, no se publica. El evaluador no modifica esos archivos.
Operador propuesto: David, con `ICTUS_AUTHOR=davidlafuentem`; por relevo, operó Juan Carlos (`jcxk`).

En la raíz de esta rama se propone crear `mlflow.db`, experimento `ictus-final-test`, y
el registro `.final-evaluation/` con recibo, agregados y artefactos locales. No existen al
preparar esta ficha. No se usaría MLflow remoto, no se enviarían pacientes ni se crearían
servicios de pago. La propuesta de destinos no autoriza ejecutar; no se ha consumido test.

## Resultado de la evaluación real

Lectura para la entrega: [informe de rendimiento](informe.md), que interpreta estos agregados
sin repetir la evaluación. Esta sección conserva la fuente publicada de los resultados.

Ejecutada **una sola vez** el 17/12/2026 por Juan Carlos (`ICTUS_AUTHOR=jcxk`), por relevo
acordado con David, que pasa a la API. Antes se confirmó que nadie la había ejecutado.
Evaluador en `6f4e384`, paquete y ficha de arriba sin cambios (hashes coincidentes), estado
`finished`. Ejecución MLflow `439ca6e1e35b4d6491bcabc333fb7659`, experimento `ictus-final-test`,
en el `mlflow.db` local de Juan Carlos; recibo en su `.final-evaluation/`, que no se borra.

| Grupo | Pacientes (positivos) | Recall | Precisión | F1 | AUC-ROC |
|---|---|---|---|---|---|
| train | 3066 (149) | 0,866 | 0,148 | 0,253 | 0,879 |
| validación (#31) | 1022 (50) | 0,900 | 0,152 | 0,260 | 0,845 |
| **test** | 1022 (50) | **0,760** | **0,138** | **0,233** | **0,833** |
| diferencia train − test | | 0,106 ⚠ | 0,010 | 0,020 | 0,046 |

Umbral 0,5137 en todos los grupos. Matriz de test (filas reales, columnas predichas):

| | predicho 0 | predicho 1 |
|---|---|---|
| **real 0** | 734 | 238 |
| **real 1** | 12 | 38 |

**Lectura.** Detecta 38 de 50 casos con antecedentes; la precisión (0,138) sigue por encima
del mínimo 0,13 de la regla. Salta la alarma de recall: 0,106 menos en test que en train.
Precisión, F1 y AUC quedan por debajo de 0,05. La validación (0,90) era optimista: el modelo
se eligió entre más de 40 ejecuciones y 30 pruebas de Optuna medidas sobre los mismos 50
positivos, y con 50 positivos cada paciente vale 2 puntos de recall (intervalo de Wilson al
95 % para 38/50: 0,63 a 0,86). La AUC casi no cambia (0,845 frente a 0,833): el modelo ordena
igual de bien y el umbral, fijado en validación, recoge menos casos. Conforme a la regla 2,
**no se reajusta nada** con este resultado.

## Evidencia local ejecutada

### Revisión humana y Windows de la base publicada

Caro [aprobó `8ab75fd`](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/pull/103#pullrequestreview-6389036988)
el 17/12/2026 y comunicó ejecución nativa en Windows 11/Git Bash: **49/49 tests del evaluador**,
`preflight` con `pending_human_review` y umbral 0,5137 sin CSV ni registro final; `task check`
con **480 correctos y 3 omitidos** (indicados como los habituales de Windows, ajenos a #103).
Confirmó la identidad de bytes/LF y la política de alarma solo informativa.

El CI Linux de ese mismo commit terminó correctamente. La aprobación y esos resultados
corresponden a `8ab75fd`: no se presentan como verificación de los cambios posteriores.
El ajuste del manejo de errores de Git se valida aparte; no modifica el paquete, la ficha,
los cálculos ni la autorización pendiente de la evaluación real.

Verificación local del ajuste posterior (17/12/2026, macOS arm64): dos regresiones fallaron
antes de envolver los errores del `git show` binario y pasan después; una tercera mantiene
el rechazo por diferencia exacta de bytes. `task check` completo correcto: **486 tests,
52 del evaluador**, más Ruff, ShellCheck, documentación, OpenSpec y backlog. El CI y la
verificación Windows de este ajuste nuevo quedan pendientes de publicación/revisión; no se
ha consultado el test real ni creado su registro MLflow. El aviso MLflow/SQLAlchemy persiste.

### Preparación histórica anterior a la publicación

El 17/12/2026, con #100/#102 integradas (`9e93137`) y la ficha concreta preparada, `task check`
completo pasa con **483 tests** (49 del evaluador), Ruff, ShellCheck, documentación, OpenSpec y
backlog. La prueba nueva verifica que la ficha coincide con el paquete publicado, su Run ID
documentado y el commit de decisión. No se ha registrado todavía la ficha mediante commit,
ni ejecutado la evaluación real. El aviso de obsolescencia MLflow/SQLAlchemy sigue explícito.

Tras integrar #99 en esta rama (`ae15bd7`), la puerta completa se repitió: **481 tests
correctos**, Ruff, ShellCheck, documentación, OpenSpec y backlog. La selección `red-optuna`
ya está publicada, pero su paquete original no está disponible localmente; no se ha
evaluado el test real ni utilizado un nuevo entrenamiento como sustituto.

Verificación del 16/12/2026, macOS arm64, usuario sin privilegios de root, entorno `.venv`
propio creado con `uv sync --frozen`. **`task check` correcto: 458 tests**, incluidos 48 del
evaluador final, Ruff, ShellCheck, documentación, OpenSpec y backlog. OpenSpec estricto válido
para `evaluate-final-model-once`. No se ha ejecutado CI de estos cambios sin publicar.

Los ensayos del evaluador usan 400 pacientes ficticios (240 train, 80 validación y 80 test),
baseline scikit-learn y red Keras diminuta. Ambos completaron evaluación y recuperación por
subprocess con consola cp1252 estricta. Dos procesos independientes sobre el mismo registro
alcanzaron exactamente una inferencia de test sintético. Se verificaron paridad con las
funciones compartidas, umbral 0,4, alarmas en su frontera, agregados, privacidad y preservación
de CSV/manifiesto/paquete sintéticos. Ninguno de estos números es rendimiento clínico.

Se reprodujeron fallos de escritura/registro y recibos alterados. Una regresión detectó que
perder el ID de una ejecución terminada podía crear otra; el recibo ahora se valida y ese
caso se bloquea. También se corrigieron preparaciones de tests que fallaban antes del
componente pretendido; se repitieron hasta observar el fallo/éxito en la frontera correcta.

La dependencia MLflow/SQLAlchemy emite un aviso de obsolescencia de `noload`; no se ha
silenciado ni modificado la dependencia para ocultarlo. El bloqueo local se probó inicialmente
en el sistema de archivos de macOS, no en un volumen de red ni entre varios equipos. La
evidencia posterior de Windows/CI de la base publicada se identifica arriba por revisión.
