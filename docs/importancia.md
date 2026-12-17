# Importancia por permutación en validación (#46)

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Datos y límites de acceso

La lectura reutiliza `src.split.load_split`: verifica la identidad del CSV y las pertenencias
del manifiesto, sin regenerarlo. El CSV completo y sus etiquetas se leen para esa comprobación;
no es una barrera física contra leer test. Solo las filas de **validación**, ordenadas por
posición, llegan a inferencia y cálculo de importancia. No se evalúa el test ni se entrena.

Se verifica además que los bytes usados para construir la tabla tengan el SHA256 del
manifiesto y que `partition_identity` coincida con el paquete. El paquete produce su propia
matriz de 22 columnas a partir de los diez predictores originales. `id` y `stroke` no entran
en inferencia. Las reglas de tipos, categorías e imputación siguen en `src.preprocess`.

Las pruebas usan exclusivamente CSV y paquetes sintéticos temporales. Tener un archivo en
la ruta correcta no basta para usarlo: debe corresponder al manifiesto y paquete verificados.
Los datos reales no se publican ni se imprimen. El análisis real de validación fue autorizado
por el usuario; no autoriza a reutilizar el test, a reajustar el paquete o a enviar datos a servicios.

## Qué significa la importancia

Se obtiene el AUC original de validación y se mezcla un predictor cada vez entre sus filas,
cinco veces, con semilla 42. Cada repetición parte de la tabla original, no del resultado de
la anterior. La importancia es **AUC original menos AUC tras mezclar**: se expresa en unidades
de AUC, no en porcentaje de pacientes. Se conservan las diez variables, incluidos valores
cero o negativos. El orden de recorrido procede de `src.preprocess.FEATURES`.

La media resume las cinco pérdidas y las barras del gráfico representan su desviación estándar
poblacional (`ddof=0`). No son intervalos de confianza sobre pacientes ni pruebas de causalidad.
Una variable correlacionada con otras puede parecer poco importante porque otra conserva
información similar. Mezclar también puede crear combinaciones poco realistas de predictores.
Validación ya participó en elegir el modelo: este análisis es exploratorio, no otra prueba independiente.

El núcleo reutiliza `src.model_package.predict` y `src.baseline.compute_metrics` para obtener
probabilidades y AUC. No depende directamente de si el modelo es Keras o scikit-learn.
Reproducibilidad: mismas entradas y entorno compatible; los tests comparan los agregados
con tolerancia absoluta `1e-12` en CPU. No se promete identidad entre hardware o librerías distintos.

## Artefactos y procedencia

El JSON conserva AUC original, tamaño y positivos de validación, semilla, repeticiones,
las diez medias/desviaciones y pérdidas por repetición. No contiene probabilidades por paciente.
Incluye huellas SHA256 del manifiesto, paquete, código compartido, lockfile y figura, y las
versiones de librerías/Python y plataforma. `code_commit` identifica la revisión base de Git;
`source_sha256` identifica los archivos realmente ejecutados, aunque aún no estén en un commit.

El SVG muestra las diez variables, la línea de cero y las pérdidas medias con su variación.
Se rechazan salidas existentes, destinos idénticos o dentro del paquete. Se valida el cálculo
antes de escribir. Son dos archivos, no una transacción: si falla una escritura, no declarar
la entrega completa; conservar el estado y revisar ambos destinos antes de volver a ejecutar.

## Ejecutar y verificar

1. Revisión: rama `feat/46-validation-permutation-importance`; usar su commit de PR cuando
   esté publicado. Requisitos: Python 3.12, entorno del lockfile, CSV verificado, manifiesto
   compartido y paquete propio. `uv sync --frozen` prepara el entorno local y puede descargar
   dependencias. No modifica el CSV ni reentrena el modelo.
2. `uv run pytest -q tests/test_importance.py`: pruebas con fixtures inventados, modelos
   sintéticos y archivos temporales; no leen el CSV real ni servicios compartidos. Se espera
   que todas pasen. El ensayo POSIX de permisos se omite si el proceso es root o en Windows;
   esa omisión no verifica el comportamiento nativo de permisos de otro sistema.
3. `task --summary model:importance` y `uv run python -m src.importance --help` solo muestran
   instrucciones. No ejecutan inferencia, no abren pacientes ni escriben resultados.
4. Con autorización para leer los datos y analizar validación, desde la raíz del proyecto:

   ```bash
   task model:importance MODEL_PACKAGE_DIR=models/2026-12-16-red-optuna-4c5e184c OUTPUT_JSON=reports/reproduction-importance.json OUTPUT_FIGURE=reports/figures/reproduction-importance.svg
   ```

   El mismo comando sirve en Git Bash/PowerShell con las herramientas del proyecto. Por omisión
   usa `data/stroke.csv` y `data/splits/manifest.json`; `CSV="ruta con espacios/stroke.csv"` y
   `MANIFEST="ruta/manifest.json"` permiten recursos existentes. No descarga el dataset ni crea
   otro reparto. Si el CSV no está en esta copia, proporcionar su ruta verificada; no copiarlo a Git.
   Los destinos predeterminados `reports/importance_validation.json` y
   `reports/figures/importance_validation.svg` ya contienen la evidencia publicada: **no se
   sobrescriben**. Por eso el comando anterior utiliza otros nombres. Si estos también existen,
   elegir un par nuevo en lugar de borrar la evidencia.
5. Esperar `Validacion: n=...; AUC original=...` y confirmación de los dos archivos nuevos:
   `reports/reproduction-importance.json` y `reports/figures/reproduction-importance.svg`.
   Este paso **lee datos, ejecuta inferencia local y escribe agregados/figura**; no envía datos
   a Internet ni escribe MLflow o SQLite. El aviso de procedencia identifica que el paquete
   se creó con otro commit; por sí solo no prueba incompatibilidad ni garantiza compatibilidad.
   Contrastar sus huellas y procedencia, nunca reentrenar para eliminarlo. Los demás avisos
   se cuentan por separado, sin imprimir mensajes que puedan contener información privada.
6. Abrir el SVG y JSON. Deben identificar validación, cinco repeticiones, semilla 42 y diez
   predictores; figura y huella `figure_sha256` deben corresponder. Contrastar las tres conclusiones
   del informe con esos agregados. No interpretar las barras como porcentajes o intervalos clínicos.
7. Para una repetición controlada, no borrar el resultado previo. Usar ambos destinos nuevos:
   `OUTPUT_JSON="carpeta propia/repeticion.json" OUTPUT_FIGURE="carpeta propia/repeticion.svg"`
   como variables adicionales de la tarea. Requiere el mismo alcance de acceso a validación.
   Esperar agregados reproducibles en el entorno documentado, no identidad entre hardware distintos.
8. Ante error de identidad, paquete, permisos o salida existente: detenerse, conservar los
   originales y revisar el recurso indicado. Si solo se escribió uno de los dos artefactos,
   no usarlo como evidencia completa. No cambiar permisos globales, datos, umbral o versiones
   para forzar un éxito. La CLI devuelve un código distinto de cero y no expone valores privados.
9. `task check`, validación OpenSpec estricta y revisión de secretos antes de publicar. Revisar
   Windows nativo y CI del commit exacto por separado: una comprobación estática CP1252/LF o
   una ejecución macOS no equivalen a esos entornos. Ejecutar verificaciones no autoriza merge.

## Diagnosticar los errores sin revelar datos

1. En la copia local de `feat/46-validation-permutation-importance` con los ajustes de revisión,
   ejecutar `uv run python -m src.importance --help`: solo muestra ayuda; debe incluir `--debug`.
2. Para una comprobación sin CSV ni inferencia, indicar una carpeta de paquete que **no exista**
   y dos destinos nuevos en una carpeta propia. Ejecutar:

   ```bash
   uv run python -m src.importance --package carpeta-inexistente --output-json diagnostico-nuevo.json --output-figure diagnostico-nuevo.svg --debug
   ```

   Si realmente falta el paquete y las salidas no existen, se espera código de salida 1,
   `FileNotFoundError` y ubicaciones como `src.importance._package_hashes:<línea>`. No se deben
   crear las salidas ni mostrarse rutas personales, mensajes de excepciones o datos. Si aparece
   «una salida ya existe», no se alcanzó la lectura del paquete: elegir otros destinos nuevos.
3. En una ejecución autorizada, añadir `--debug` al comando Python permite localizar el fallo
   por tipo, módulo, función y línea. No muestra traza completa, líneas fuente ni variables;
   tampoco lo activa `DEBUG=1`. Mantiene el código de error y no cambia permisos o recursos.
   La opción no evita los efectos del comando: si las entradas son válidas, ejecuta el análisis
   y escribe las dos salidas nuevas. No repetir el cálculo real solo para probar el diagnóstico.
4. `uv run pytest -q tests/test_importance.py -k "debug or load_warnings"` verifica diagnóstico
   y avisos con recursos sintéticos temporales. Si falla, conservar la salida sanitizada para
   revisión; no publicar datos privados ni sustituir el paquete para forzar un éxito.

Los JSON futuros conservan `load_warning_count` y añaden `load_warnings`, con los recuentos
`commit_mismatch` y `other`; su suma coincide con el total. La clasificación conocida exige
el mensaje exacto, categoría `UserWarning` y los commits correspondientes al paquete/código.
Los avisos desconocidos no se descartan ni se presentan como inocuos. El JSON y SVG ya
publicados **no se regeneran**: sus huellas siguen identificando el generador original, no
estos ajustes de diagnóstico. Para revisar aquellas huellas hay que usar la revisión original.

## Evidencia observada

- Lectura real y cálculo sobre validación autorizados; ejecución sobre la base `5b3aa25`,
  con huellas de los archivos ejecutados registradas en el JSON. Validación: 1.022 pacientes,
  50 positivos; AUC original 0,8453909465020575, idéntico al de `config.json` del paquete.
- CSV original, manifiesto, ficha, paquete, lockfile y resultados finales previos conservan
  sus bytes y fecha de modificación tras el cálculo. No se repite el test ni se escribe MLflow.
- SVG reproducido byte a byte desde el JSON sin inferencia y revisado visualmente mediante
  una imagen temporal completa: diez etiquetas, línea de cero y barras sin truncar.
- Se detectaron espacios finales propios de la serialización SVG de Matplotlib. Se añadió
  una regresión y normalización en el generador; tras conservar los artefactos iniciales,
  se repitió validación con la misma configuración. Todos los agregados fueron idénticos;
  solo cambiaron las huellas del generador y de la figura. No se repitió el test reservado.
- Pruebas iniciales de importancia y portabilidad: 80 correctas, sin omisiones en macOS,
  incluidas integraciones sintéticas scikit-learn/Keras y un fallo real de escritura POSIX
  en un directorio temporal sin permiso, ejecutado con el usuario no privilegiado actual.
  No acredita permisos nativos de Windows ni producción Linux. La revisión de Windows y
  CI del commit publicado se verifican por separado y siguen pendientes en esta evidencia.
- Comprobación local completa sobre la implementación: `task check`, **682 tests correctos**,
  sin omisiones; Ruff, formato, ShellCheck, documentación, OpenSpec y backlog correctos.
  Tres avisos conocidos conservados. No atribuir este resultado al commit remoto antes de
  comprobar su CI; los escaneos de historial y archivos actuales se registran por separado.
- Commit de implementación `3ce22aa`: comprobación local completa y
  [CI Linux 50131209189](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/50131209189)
  correctos, 682 tests sin omisiones, incluidos los tests de permisos POSIX en CI. Revisión
  solicitada a Juan Carlos en la PR #111. Windows nativo sigue pendiente; los cambios posteriores
  de documentación deben consultar sus propios checks, no heredan automáticamente esta evidencia.
- Evidencia posterior de [Caro sobre `4ac0da5`](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/pull/111#issuecomment-7817577025):
  Windows 11/Python 3.12.10, 79 pruebas correctas y una omisión prevista por permisos POSIX;
  AUC y 50 pérdidas idénticos y SVG igual byte a byte. También comprobó rechazo de salidas
  existentes y ayuda en consola cp1252. Es evidencia comunicada por Caro de esa revisión,
  no una ejecución Windows de los ajustes locales posteriores ni una aprobación formal.
- Ajustes locales de revisión sobre `4ac0da5`: 17 casos de diagnóstico/avisos correctos;
  `task check` completo con **699 tests correctos, sin omisiones**, tres avisos conocidos y
  controles estáticos/documentales correctos. La regresión incluye `python -m src.importance`
  con paquete inexistente: llega a lectura, identifica el punto del código y no revela su ruta.
  Sin repetir análisis real ni modificar JSON/SVG publicados. CI y Windows de estos ajustes
  quedan pendientes de publicación y comprobación; no heredan la evidencia de `4ac0da5`.
