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
[propuesta](../openspec/changes/define-local-prediction-api/specs/local-prediction-api/spec.md);
los esquemas ejecutables están en `api/schemas.py`. La revisión se solicita a Juan Carlos (`jcxk`).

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
La entrada se comprueba antes que la disponibilidad: una entrada inválida devuelve 422,
aunque falte el modelo. Sin paquete utilizable, se mantiene `/health` y se requiere corregir
la configuración y reiniciar; no se carga un predictor de prueba como respaldo.

## Arranque y configuración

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
No descarga modelos, no abre CSV, no evalúa el test ni registra MLflow. No guarda entradas
o predicciones. No lee `.env` automáticamente: el archivo de ejemplo no activa variables.
Sin la variable configurada puede arrancar `task api`, pero `/predict` responderá 503.
En PowerShell, definir primero `$env:MODEL_PACKAGE_DIR='models/2026-12-16-red-optuna-4c5e184c'`
y ejecutar `task api`. No se ofrece interfaz web de formulario en estas issues; `/docs`
es la documentación interactiva de FastAPI, para pruebas únicamente con datos inventados.

## Verificación numerada de #34–#37

Revisión: rama `feat/34-local-prediction-api`; usar el commit publicado en la PR. Requisitos:
Python 3.12 y herramientas del [README](../README.md), paquete versionado y puerto 8000 libre.
No hace falta CSV, base MLflow, credenciales ni ejecutar #32. Los resultados esperados siguientes
no sustituyen la evidencia observada al final de esta guía.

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
   Solo comprueba vida del proceso; si aparece otro servicio, detenerse e identificarlo.
5. Enviar este paciente **totalmente inventado**; realiza inferencia local sin guardar datos:

   ```bash
   curl -s http://127.0.0.1:8000/predict \
     -H 'Content-Type: application/json' \
     -d '{"age":50,"avg_glucose_level":100,"bmi":null,"hypertension":0,"heart_disease":0,"gender":"Female","ever_married":"No","work_type":"Private","Residence_type":"Urban","smoking_status":"Unknown"}'
   ```

   Esperar HTTP 200 y los siete campos del contrato, con el umbral leído del paquete, no
   editable por el cliente. `patient_warnings` debe incluir el aviso de IMC estimado.
   La probabilidad calculada para este ejemplo no acredita rendimiento del modelo.
6. Repetir añadiendo `-i` a curl y cambiando `"age":50` por `"age":"PRIVATE_MARKER"`:
   esperar HTTP 422, `error.code="invalid_request"` y `fields=["age"]`, sin el marcador
   en la respuesta. Ante un 500, conservar salida sanitizada; no publicar datos privados.
7. Detener **solo el servidor propio** con Ctrl+C. Para comprobar ausencia de modelo,
   arrancar con `MODEL_PACKAGE_DIR=missing-own-package task api`: `/health` mantiene 200 y
   el mismo paciente válido devuelve 503. Detenerlo después. No cambiar registros de evaluación.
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

## Evidencia local observada (17/12/2026)

- Base `6f4e384`, rama `feat/34-local-prediction-api`, cambios aún sin commit: `task check`
  completo correcto en macOS arm64/Python 3.12.11, **606 tests, sin omisiones**, tres avisos
  conservados (cliente Starlette/httpx, commit del paquete, MLflow/SQLAlchemy).
- **112 tests nuevos de API**, incluyendo cuatro ensayos de CLI: arranque en proceso propio,
  importación sin carga, HTTP real con el paquete final, health 200, predicción 200, error 422,
  modelo ausente 503 y cierre del proceso propio. Se reprodujeron por programa las peticiones
  de la guía; no se atribuye una ejecución manual en PowerShell o Windows.
- Las integraciones HTTP con paquetes scikit-learn/Keras sintéticos y con el paquete final
  coinciden con `predict` sobre las mismas entradas inventadas. Los tests comprueban que no
  cambian archivos, pesos ni estado del preprocesador y que no se llama a ajuste, CSV o MLflow.
  Son comprobaciones de funcionamiento, no métricas de rendimiento clínico.
- Añadir `httpx` y `httpcore` no cambió versiones de dependencias preexistentes. Con permiso
  específico, se regeneró el EDA en una carpeta aislada sobre entrenamiento verificado:
  estadísticas y cuatro SVG idénticos; solo cambió `uv_lock_sha256` del JSON. El CSV original,
  manifiesto y paquete final permanecen sin cambios. No se ejecutó el test reservado aquí.
- Windows nativo, revisión de Juan Carlos y CI de esta entrega siguen pendientes; la evidencia de
  otras PR no los sustituye. Durante el trabajo `main` avanzó hasta `3298444` con documentación
  y archivados, sin cambios en el código de inferencia/preprocesado. La entrega inicial
  `81d334e` se publicó sin sincronizar, por indicación del usuario; su `task check` posterior
  también terminó con 606 tests correctos, sin omisiones.
- Tras confirmar el conflicto en la PR #106, el usuario autoriza integrar `origin/main`
  `3298444` en la rama de la API. Se reconcilia el README conservando la guía didáctica, la
  evaluación final publicada y las instrucciones de API. Esta sincronización no fusiona
  la PR en `main`. La comprobación de la revisión integrada se registra por separado.
