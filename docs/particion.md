# Partición reproducible · issue #14

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
El adelanto de #14 antes del EDA está autorizado por David; falta confirmación del resto
del equipo sobre el acuerdo. No se afirma que la partición esté integrada o publicada.

## Qué hace

Reserva entrenamiento, validación y test según la configuración de [src/split.py](../src/split.py).
El [acuerdo](agents/acuerdos.md) registra la decisión. No hay un segundo algoritmo en notebooks.
Entrenamiento sirve para explorar y ajustar; validación para elegir modelo y umbral;
test para una única evaluación final, nunca para elegir esas decisiones.

El manifiesto compartido `data/splits/manifest.json` contiene posiciones de filas desde cero,
no los datos de los pacientes. Incluye la huella SHA256 del CSV, configuración, número
de filas y versiones. Cambiar el contenido u orden del CSV invalida su correspondencia.
Una segunda ejecución compatible reutiliza el archivo sin modificarlo ni recalcular índices.
Es el único archivo permitido en Git bajo `data/`; el CSV y los demás datos siguen excluidos.
David acepta compartir la reserva existente propuesta por Carolay; la publicación y la
aprobación final de la PR siguen pendientes. No se genera otro reparto para cada compañero.
No se hace sobremuestreo ni se entrena ningún modelo.

## Verificación paso a paso

1. **Rama y requisitos.** Usar `feat/14-stratified-data-split` desde la raíz del repositorio,
   independientemente del nombre de la carpeta. Comprobar con `git status --short --branch`
   (solo lectura). Se necesitan Python 3.12, uv y go-task; para la comprobación completa,
   las herramientas indicadas en el README. Ejecutar `uv sync --frozen` si falta el entorno:
   descarga dependencias y escribe `.venv/` local, sin cambiar `uv.lock` ni llamar a modelos.
2. **Datos.** Ejecutar `task data:fetch`: descarga de Kaggle solo si falta la copia válida,
   escribe `data/stroke.csv` y comprueba el hash aprobado por el equipo. Si el CSV ya está
   verificado, no descarga. No subirlo ni sustituirlo por otra versión. Si falla la descarga
   o el hash, seguir las instrucciones del comando; no generar particiones con otro CSV.
3. **Validar la reserva compartida.** Confirmar que existe `data/splits/manifest.json` y
   ejecutar `task data:split`. Lee el CSV y reutiliza el manifiesto sin escribirlo.
   Si falta, detenerse y recuperar con el equipo la copia de la revisión aprobada, no generar
   un reparto independiente. Debe informar `train: 3066`, `validation: 1022`, `test: 1022`
   para el archivo aprobado de 5110 filas, sin filas individuales ni métricas predictivas.
4. **Repetir sin cambiar.** Guardar primero tamaño y fecha del manifiesto con
   `uv run python -c "from pathlib import Path; s=Path('data/splits/manifest.json').stat(); print(s.st_size, s.st_mtime_ns)"`.
   Repetir `task data:split` y la lectura de `stat()`: tamaño y `st_mtime_ns` deben coincidir.
   Esto solo lee el CSV/manifiesto existente; no debe reescribirlo.
5. **Comprobar el reparto de positivos.** El siguiente bloque solo lee y muestra agregados
   de estratificación, no predicciones ni evaluación del test:

   ```sh
   uv run python - <<'PY'
   import csv
   from src.split import DEFAULT_CSV, load_split
   manifest = load_split()
   with DEFAULT_CSV.open(newline='', encoding='utf-8') as file:
       labels = [int(row['stroke']) for row in csv.DictReader(file)]
   for name, indices in manifest['indices'].items():
       positives = sum(labels[i] for i in indices)
       print(name, 'filas:', len(indices), 'ictus registrados:', positives,
             'porcentaje:', round(100 * positives / len(indices), 2))
   PY
   ```

   Esperado: proporciones cercanas al total, cada fila en un solo grupo. Los tests
   comprueban automáticamente cobertura e intersecciones. Este bloque no debe usarse
   para probar semillas y seleccionar una partición por sus resultados.
6. **Pruebas aisladas.** Ejecutar `uv run pytest -q tests/test_split.py`.
   Utiliza pacientes sintéticos en temporales locales; no necesita Kaggle ni AGY.
   Prueba errores y confirma que un archivo incompatible no se sobrescribe.
   Para comprobar el origen sin disponer del CSV, ejecutar
   `uv run pytest -q tests/test_split.py -k shared_manifest`: deben pasar tres casos.
   Compara la huella del manifiesto con el valor predeterminado de `scripts/data-fetch.sh`,
   la fuente de verdad de la descarga, y simula otra huella para comprobar su rechazo.
   No modifica el manifiesto real; solo crea temporales de pruebas y cachés locales.
   `task check` añade el resto de comprobaciones locales; la validación OpenSpec usa npx
   y puede necesitar descargar su herramienta. No publica ni activa CI remoto.
7. **Comprobar la excepción de Git.** Ejecutar `git check-ignore data/stroke.csv`: debe
   listar el CSV. Ejecutar `git check-ignore data/splits/manifest.json`: no debe mostrar nada
   (su código de salida 1 es el esperado: no está ignorado). Son consultas locales.
   `git status --short` puede mostrar el manifiesto como nuevo mientras se prepara esta
   corrección; nunca debe mostrar el CSV. Tras incorporarlo a una revisión, el manifiesto
   tampoco aparecerá si está intacto. Si el CSV no está ignorado, detenerse.
8. **Versiones distintas, prueba aislada.** Ejecutar
   `uv run pytest -q tests/test_split.py -k version`. Usa datos sintéticos y simula versiones
   distintas sin instalarlas: debe mostrar todas las pruebas correctas. Comprueba aviso,
   pertenencias y archivo intactos, y rechazo de metadatos o índices inválidos.

## Cómo reutilizar en el EDA y los modelos

Desde la raíz, `from src.split import load_split; manifest = load_split()` valida y carga
las mismas pertenencias. Para un DataFrame con el orden original del CSV, seleccionar
`df.iloc[manifest['indices']['train']]` para el EDA. No ordenar, filtrar ni reindexar
antes de aplicar las posiciones. El notebook debe poder importar el módulo desde la raíz.

Compartir la revisión de código, `uv.lock` y el mismo manifiesto, nunca el CSV. La identidad
de la reserva es el archivo compartido, no volver a ejecutar el algoritmo. La configuración
y el entorno fijado siguen siendo relevantes para reproducir su generación original.
La versión de scikit-learn registrada indica con qué entorno se generó; una versión instalada
distinta emite un aviso después de validar CSV, configuración e índices, pero permite la carga
sin recalcular ni modificar el archivo. El aviso no certifica que otros modelos o procesos
del proyecto sean compatibles con esa versión.

## Errores y límites

- Si ya existe un manifiesto incompatible, el comando falla y lo conserva. No borrarlo ni
  usar otro destino para escoger otra partición: investigar el cambio con el equipo.
- Si hay `id` vacío/repetido, se detiene. No eliminar pacientes automáticamente; acordar
  cómo agruparlos. Un `id` único no demuestra que la fuente identifique pacientes únicos.
- El archivo se publica completo sin reemplazar destinos mediante un enlace duro en el
  mismo directorio. Un sistema de archivos sin ese soporte debe fallar sin sobrescritura.
  Esto incluye FAT/exFAT: usar un sistema de archivos con soporte de enlaces duros.
  No se sustituye esta protección por un reemplazo que pueda borrar una reserva existente.
  La comprobación nativa local es macOS arm64, usuario no root; no equivale a Windows ni CI Linux.
- El manifiesto se escribe con **LF explícito** en cualquier plataforma. Está versionado y
  `.gitattributes` fuerza `eol=lf`, así que sin fijarlo Windows traduciría el salto final a
  CRLF: mismos datos, bytes distintos de los del checkout, y el `manifest_sha256` que el
  informe EDA registra sobre esos bytes dejaría de cuadrar. Verificado en Windows nativo
  el 16/12/2026 (#83).
- Reservar índices no impide físicamente leer el test. La prohibición de usarlo para
  decisiones es una regla de trabajo, no un control de acceso implementado.

La evidencia de ejecución y las limitaciones actualizadas están en el
[registro del proyecto](../PROJECT_LOG.md). Ningún paso autoriza commits, publicación o merge.
