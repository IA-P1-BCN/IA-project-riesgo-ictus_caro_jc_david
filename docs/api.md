# API local de clasificación (#34–#37)

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Contrato

`GET /health` devuelve `{"status":"ok"}`: indica que el proceso responde, **no** que el modelo
esté disponible. `POST /predict` admite un único paciente sintético, con los diez campos
de [preprocesado](../openspec/specs/patient-preprocessing/spec.md). Todos son requeridos;
`bmi` puede ser `null`, pero no puede omitirse. Textos numéricos, booleanos, números no finitos,
categorías desconocidas y campos adicionales (`id`, `stroke`, `threshold`, rutas…) se rechazan.

La respuesta correcta tiene `class` (0/1), `probability` (probabilidad de `stroke=1`),
`version`, `threshold`, `threshold_provenance`, `warnings` (avisos generales de la consulta)
y `patient_warnings` (del paciente, como IMC estimado). No es un diagnóstico ni una predicción
validada de riesgo futuro. La autoridad del contrato HTTP es la
[propuesta](../openspec/specs/local-prediction-api/spec.md);
los esquemas ejecutables están en `api/schemas.py`.

La API entrega los diez campos a `src.model_package.predict`; **el preprocesador ya ajustado
del paquete** genera las 22 columnas del modelo. La API no aprende otra mediana, prepara otra
matriz, decide otro umbral ni despacha según Keras/scikit-learn.

## Errores

Formato: `{"error":{"code":"invalid_request","message":"...","fields":["age"]}}`.

| HTTP | Código | Significado |
|---|---|---|
| 422 | `invalid_request` | Entrada incorrecta; `fields` solo contiene campos conocidos o `$` para el cuerpo. |
| 503 | `model_unavailable` | Entrada válida, pero el paquete no se pudo cargar. |
| 500 | `internal_error` | Fallo de inferencia o salida incompatible; no se inventa una predicción. |

Nunca se devuelve el cuerpo recibido, claves desconocidas, valores privados, rutas o trazas.
Las respuestas de `/health` y `/predict`, incluidos sus errores, declaran
`Content-Type: application/json; charset=utf-8` para que PowerShell 5.1 interprete las tildes.
La entrada se comprueba antes que la disponibilidad: una entrada inválida devuelve 422,
aunque falte el modelo. Sin paquete utilizable, se mantiene `/health` y se requiere corregir
la configuración y reiniciar; no se carga un predictor de prueba como respaldo.

## Arranque y configuración

Para presentar el programa: [guion operativo y plan B de la demo](demo.md).

Desde la raíz del proyecto, en macOS, Linux o Git Bash de Windows:

```bash
MODEL_PACKAGE_DIR=models/2026-12-16-red-optuna-4c5e184c task api
```

`MODEL_PACKAGE_DIR` es una ruta propia y confiable, absoluta o relativa a la raíz del proyecto.
No se busca el modelo más reciente. Solo se carga una vez por arranque; cambiar la variable
requiere reiniciar. **Un pickle puede ejecutar código: no utilizar paquetes ajenos.**
El aviso de carga con advertencias recuerda comprobar procedencia/entorno; no autoriza a
reentrenar ni a cambiar el umbral. El aviso conocido de commit distinto es esperado.

La tarea escucha solo en `127.0.0.1:8000`, con un proceso, sin recarga ni logs de acceso.
No descarga modelos, no abre CSV, no evalúa el test ni registra MLflow. Guarda cada predicción
servida en SQLite (ver la sección siguiente). No lee `.env` automáticamente: el archivo de ejemplo no activa variables.
Sin la variable configurada puede arrancar `task api`, pero `/predict` responderá 503.
En PowerShell, definir primero `$env:MODEL_PACKAGE_DIR='models/2026-12-16-red-optuna-4c5e184c'`
y ejecutar `task api`. **`http://127.0.0.1:8000/`** abre un formulario sencillo (estilo Streamlit)
que llama a `/predict` y muestra clase, probabilidad frente al umbral y avisos; no carga nada
de Internet. `/docs` es la documentación interactiva de FastAPI. En los dos, solo datos inventados.

## Registro de predicciones en SQLite (#40, #41)

Autor de esta sección: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

Para auditar la API, cada respuesta 200 de `/predict` se guarda en la tabla `predictions`:

| Columna | Contenido |
|---|---|
| `id`, `created_at` | orden de llegada y fecha UTC (ISO 8601) |
| `source` | `api` (llamada real) o `synthetic` (`task api:seed`) |
| `input_json` | los diez predictores validados, en JSON |
| `predicted_class`, `probability` | la misma respuesta devuelta al cliente |
| `model_version`, `threshold` | paquete y umbral que la produjeron |

- **Dónde:** `PREDICTIONS_DB`. `task api` usa `data/predictions.db`, ignorado por Git. Sin la
  variable (`uv run python -m api` o los tests) no se guarda nada.
- **Qué no se guarda:** las peticiones 422 (entrada inválida) y 503 (sin modelo).
- **Si no se puede guardar**, `/predict` responde 500 sin predicción: ninguna respuesta queda
  sin auditar.
- **Solo pacientes sintéticos** en pruebas y demo ([security](agents/security.md)).

```sh
task api:seed N=20   # 20 pacientes inventados (semilla 42), predichos con el modelo final
task api             # cada POST /predict añade una fila
task api:log LAST=5  # últimas 5 filas, una por línea en JSON
```

La imagen Docker no fija `PREDICTIONS_DB`: en contenedor no se registra hasta configurar un
volumen escribible. En [Render](despliegue.md) no se configura: es una URL pública. Contrato: [spec](../openspec/specs/local-prediction-api/spec.md).

## Verificación numerada de #34–#37

Usar la revisión de código que se vaya a comprobar; la [PR #106](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/pull/106)
identifica la entrega de #34–#37. Requisitos:
Python 3.12 y herramientas del [README](../README.md), paquete versionado y puerto 8000 libre.
No hace falta CSV, base MLflow, credenciales ni ejecutar #32. Los resultados esperados siguientes
no sustituyen la evidencia de una ejecución concreta.

1. `uv sync --frozen`: crea/actualiza **solo el entorno local** según el lockfile y puede
   descargar dependencias. Se espera finalizar sin errores. Ante fallo, resolver el entorno;
   no cambiar versiones o regenerar el modelo para forzar la carga.
2. `uv run pytest -q tests/test_api_validation.py tests/test_api.py tests/test_api_integration.py tests/test_api_cli.py`:
   se esperan tests correctos. Crean modelos/datos inventados en temporales y un servidor
   local propio. La integración con el paquete final solo usa pacientes inventados.
   Si el puerto 8000 está ocupado, el ensayo de red se omite con aviso: no mata procesos
   ajenos y esa omisión deja la comprobación pendiente, no verificada.
3. En una terminal, ejecutar el comando de arranque anterior. Carga el paquete y ocupa el
   puerto local; no es una publicación en Internet ni una evaluación clínica.
4. En otra terminal, `curl -s http://127.0.0.1:8000/health`: esperar `{"status":"ok"}`.
   En PowerShell: `Invoke-RestMethod -Uri http://127.0.0.1:8000/health`, esperar `status = ok`.
   Solo comprueba vida del proceso; si aparece otro servicio, detenerse e identificarlo.
5. Enviar este paciente **totalmente inventado**; realiza inferencia local y, si se arrancó
   con `task api`, guarda la predicción y sus entradas en SQLite, como se describe arriba:

   ```bash
   curl -s http://127.0.0.1:8000/predict \
     -H 'Content-Type: application/json' \
     -d '{"age":50,"avg_glucose_level":100,"bmi":null,"hypertension":0,"heart_disease":0,"gender":"Female","ever_married":"No","work_type":"Private","Residence_type":"Urban","smoking_status":"Unknown"}'
   ```

   **PowerShell 5.1:** usar `Invoke-RestMethod`, no trasladar las comillas de `curl.exe -d`
   desde bash; Windows puede quitarlas y convertir el paciente válido en un JSON inválido.
   En la segunda terminal, preparar el mismo paciente inventado y enviarlo:

   ```powershell
   $body = '{"age":50,"avg_glucose_level":100,"bmi":null,"hypertension":0,"heart_disease":0,"gender":"Female","ever_married":"No","work_type":"Private","Residence_type":"Urban","smoking_status":"Unknown"}'
   $prediction = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/predict -ContentType 'application/json' -Body $body
   $prediction | ConvertTo-Json -Depth 10
   ```

   Esperar HTTP 200 y los siete campos del contrato, con el umbral leído del paquete, no
   editable por el cliente. `patient_warnings` debe incluir el aviso de IMC estimado.
   Las tildes de `threshold_provenance.rule` deben leerse correctamente, sin `mÃ¡ximo`.
   La probabilidad calculada para este ejemplo no acredita rendimiento del modelo.
6. Repetir añadiendo `-i` a curl y cambiando `"age":50` por `"age":"PRIVATE_MARKER"`:
   esperar HTTP 422, `error.code="invalid_request"` y `fields=["age"]`, sin el marcador
   en la respuesta. Ante un 500, conservar salida sanitizada; no publicar datos privados.
   En PowerShell, usar el mismo `$body` del paso 5. Una respuesta 422 provoca una excepción;
   este bloque captura esa respuesta y muestra su código HTTP, que debe ser `422`:

   ```powershell
   $invalidBody = $body -replace '"age":50', '"age":"PRIVATE_MARKER"'
   try {
       Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/predict -ContentType 'application/json' -Body $invalidBody
   } catch {
       if ($null -eq $_.Exception.Response) { throw }
       [int]$_.Exception.Response.StatusCode
   }
   ```

7. Detener **solo el servidor propio** con Ctrl+C. Para comprobar ausencia de modelo,
   arrancar con `MODEL_PACKAGE_DIR=missing-own-package task api`: `/health` mantiene 200 y
   el mismo paciente válido devuelve 503. Detenerlo después. No cambiar registros de evaluación.
   En PowerShell, en la terminal del servidor, cambiar **solo la variable del proceso local**:

   ```powershell
   $env:MODEL_PACKAGE_DIR = 'missing-own-package'
   task api
   ```

   En la segunda terminal, repetir el comando de health del paso 4: esperar `ok`. Repetir
   el bloque `try/catch` del paso 6 sustituyendo `-Body $invalidBody` por `-Body $body`:
   debe mostrar `503`, no `422`. Detener el servidor propio con Ctrl+C. Para volver a usar
   el modelo, restablecer `$env:MODEL_PACKAGE_DIR='models/2026-12-16-red-optuna-4c5e184c'`
   antes del siguiente arranque. Estas variables no modifican `.env` ni archivos del modelo.
8. `task check` y validación estricta de `define-local-prediction-api`: esperar verde.
   Los escáneres no garantizan ausencia absoluta de secretos. No publicar ni aprobar por el
   mero hecho de ejecutar estos comandos. Windows nativo y CI del commit publicado se
   comprueban por separado y quedan pendientes hasta tener evidencia de esa revisión.

## Límites

Los tests sustituyen dependencias solo mediante la fábrica Python de aplicación. El servidor
normal usa siempre `load_package` y `predict` reales; no existe una variable para activar
predicciones ficticias. Las consultas se serializan dentro de cada aplicación para proteger
la inferencia compartida y la captura de advertencias. No se promete escalado o sincronización
entre procesos, servicio clínico ni autenticación para acceso público.

`httpx` es dependencia de desarrollo explícita del cliente ASGI. La versión actual de Starlette
avisa de que ese cliente migrará a `httpx2`: el aviso no se silencia y no afecta a la API servida.
No se añade otra migración de dependencias a esta entrega. Persisten los avisos ya conocidos
de compatibilidad de commit del paquete y obsolescencia MLflow/SQLAlchemy en los tests existentes.

## Evidencia y versiones

Los resultados dependen del commit y del entorno. El [registro](../PROJECT_LOG.md) conserva
las decisiones y comprobaciones breves; la PR enlaza ejecuciones de CI y evidencia de revisión.
La evidencia de un commit anterior no verifica automáticamente cambios posteriores.
