# Guion operativo de la demo local (#50)

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Este guion indica qué ejecutar y dónde mirar, no sustituye las diapositivas ni el ensayo
de #49/#51. Los comentarios breves se refieren a lo que muestra la aplicación.

## Preparación antes de presentar

1. Usar la revisión de la rama conjunta `docs/45-performance-report` que se vaya a mostrar,
   inicialmente desde `main` `03da46e`; anotar el commit de su PR cuando exista. Preparar Python 3.12,
   `task`, `uv` y las dependencias con `uv sync --frozen` **antes** de la demo. Ese comando
   crea/actualiza el entorno local y puede descargar paquetes; no hacerlo sin conexión.
2. Comprobar que está el paquete propio `models/2026-12-16-red-optuna-4c5e184c/` de Git,
   sin copiar CSV, `.env`, credenciales o bases MLflow al equipo de presentación.
   Nunca cargar un pickle ajeno. Para esta demo no hacen falta datos reales ni MLflow.
3. Abrir dos terminales en la raíz del proyecto: **servidor** y **peticiones**. Dejar libre
   el puerto 8000. Si otro programa lo usa, identificarlo; no detener procesos ajenos.
   Preparar el mismo commit y dependencias en un segundo portátil si va a ser el respaldo.

## Recorrido: arranque, vida y consulta

### 1. Terminal «servidor»: arrancar la API

macOS, Linux o Git Bash:

```bash
UV_NO_SYNC=1 MODEL_PACKAGE_DIR=models/2026-12-16-red-optuna-4c5e184c task api
```

PowerShell 5.1:

```powershell
$env:UV_NO_SYNC = '1'
$env:MODEL_PACKAGE_DIR = 'models/2026-12-16-red-optuna-4c5e184c'
task api
```

`UV_NO_SYNC=1` evita sincronizar dependencias durante el arranque; el entorno debe estar
preparado. Se carga el paquete una vez y se abre solo `127.0.0.1:8000`, sin publicación
en Internet. Esperar el mensaje de arranque completo. Un aviso de procedencia del paquete
no autoriza a regenerarlo. Si no arranca, pasar al plan B; no improvisar una reinstalación.

### 2. Terminal «peticiones»: comprobar que el proceso responde

En bash: `curl -sS http://127.0.0.1:8000/health`.
En PowerShell: `Invoke-RestMethod -Uri http://127.0.0.1:8000/health`.

Mirar `status`: se espera `ok`. Comentario: «El proceso responde. Esta ruta no comprueba
si el modelo puede predecir; lo veremos en la siguiente petición».

### 3. Enviar un paciente totalmente inventado

En bash, pegar en la terminal «peticiones»:

```bash
curl -sS -i http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"age":50,"avg_glucose_level":100,"bmi":null,"hypertension":0,"heart_disease":0,"gender":"Female","ever_married":"No","work_type":"Private","Residence_type":"Urban","smoking_status":"Unknown"}'
```

En PowerShell 5.1, usar `Invoke-RestMethod`, no las comillas de `curl.exe -d`:

```powershell
$body = '{"age":50,"avg_glucose_level":100,"bmi":null,"hypertension":0,"heart_disease":0,"gender":"Female","ever_married":"No","work_type":"Private","Residence_type":"Urban","smoking_status":"Unknown"}'
$prediction = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/predict -ContentType 'application/json' -Body $body
$prediction | ConvertTo-Json -Depth 10
```

Esperar HTTP 200; PowerShell muestra el objeto recibido sin imprimir normalmente el código.
Mirar `version`, `class`, `probability`, `threshold` y `patient_warnings`:

- `version`: identifica el paquete cargado, no una descarga automática del último modelo.
- `class`: 0 significa sin antecedentes predichos; 1, con antecedentes predichos.
- `probability`: puntuación del modelo para la clase positiva; no riesgo clínico futuro validado.
- `threshold`: procede del paquete, aproximadamente 0,5137; no lo elige el cliente.
- `patient_warnings`: debe avisar del IMC estimado porque enviamos `bmi: null`.

Comentario: «Esta salida corresponde a un paciente inventado. El paquete conserva su
preprocesado y umbral; la consulta no entrena ni demuestra exactitud, pero queda registrada».
No fijar de memoria una probabilidad ni presentar una respuesta escrita como si fuese en vivo.

### 3b. El mismo paciente desde el formulario

Abrir `http://127.0.0.1:8000/` en el navegador (o la URL de Render, despertada antes con
`task render:check`). Pulsar **Rellenar ejemplo** y **Predecir**: se ven la clase, la
probabilidad sobre una barra con la marca del umbral y los avisos. Vaciar la edad y volver a
predecir: la API responde 422 y el campo se marca en rojo. La página no carga nada de Internet.

### 4. Mostrar el registro de auditoría (#40, #41)

`task api` guarda cada predicción servida en `data/predictions.db` (SQLite, ignorado por Git).
En la terminal «peticiones» (con `UV_NO_SYNC=1`, igual que el servidor):

```bash
UV_NO_SYNC=1 task api:log LAST=3
```

En PowerShell: `$env:UV_NO_SYNC = '1'` y después `task api:log LAST=3`.
Mirar la última línea: `source` `api`, la entrada enviada y la misma `predicted_class` y
`probability` de la respuesta. Comentario: «Cada predicción queda auditada; si no se pudiera
guardar, la API respondería 500 sin dar la predicción». Para tener filas previas, ejecutar
antes de presentar `task api:seed N=10`: diez pacientes inventados, marcados `synthetic`.

### 5. Mostrar rechazo de una entrada inválida, si hay tiempo

Usar la misma petición cambiando únicamente `"age":50` por `"age":"PRIVATE_MARKER"`.
En bash, `-i` permite ver HTTP 422. Para PowerShell y su captura de errores, seguir el
[paso 6 de la guía de API](api.md#verificación-numerada-de-34–37).
Mirar `invalid_request` y el campo `age`, sin el marcador en la respuesta. Comentario:
«La API rechaza una edad escrita como texto, no consulta al modelo y no guarda la petición».
Ante un 503 con el paciente válido, no hay paquete disponible: detenerse y revisar configuración;
un 500 es un fallo interno, no una clasificación alternativa. No exponer trazas ni datos privados.

### 6. Cerrar

En la terminal «servidor», Ctrl+C para detener **solo el proceso que hemos arrancado**.
`data/predictions.db` se conserva con las predicciones inventadas de la demo; no se sube a Git.
No ejecutar entrenamiento ni la evaluación final del test durante la presentación.

## Plan B: qué hacer si falla algo

| Incidencia | Acción concreta | Qué se puede afirmar |
|---|---|---|
| No hay Internet | Mantener el servicio y las peticiones a `127.0.0.1`; usar el entorno ya preparado y `UV_NO_SYNC=1`. | Es una consulta local real si responde 200. No necesita red externa. |
| `/docs` no abre o está en blanco | Usar los comandos anteriores. La interfaz interactiva de FastAPI carga recursos externos; no confiar en ella sin Internet. | La documentación web puede fallar aunque la API funcione. |
| Falla el portátil principal | Abrir las mismas dos terminales en el segundo portátil previamente preparado, con el mismo commit y paquete. | Solo llamarlo respaldo verificado después de probarlo en ese equipo. |
| No hay ningún portátil operativo o no carga el modelo | Explicar la petición y respuesta documentadas en la guía de API, o usar material de un ensayo real si ya existe y está identificado como grabado. | Declarar que no se ha podido ejecutar la demo en vivo; no fingir una predicción ni activar un modelo de prueba. |

El respaldo no está verificado por escribir este plan. No se genera aquí una grabación ni
se da por realizado el ensayo del equipo. No cambiar el modelo, instalar dependencias de
emergencia o repetir el test para ocultar un fallo de la demo.

## Verificación numerada de #50

1. Revisar requisitos, commit y procedencia del paquete. Sin esos recursos, marcar el ensayo
   pendiente; no usar errores de instalación como prueba de un error del modelo.
2. En un equipo preparado y con puerto libre, seguir los pasos 1–4: deben observarse arranque,
   health `ok`, HTTP 200 y los campos anteriores; con el paso 4, la fila nueva en `task api:log`.
   Son consultas locales con datos inventados; solo escriben en `data/predictions.db`, local e
   ignorado por Git, y no cambian registros remotos. Detener después el servidor propio.
3. Volver a ensayar sin conexión externa, manteniendo la interfaz local disponible. Repetir
   health y predicción por terminal; esperar la misma funcionalidad. Desconectar la red puede
   interrumpir otras aplicaciones: coordinarlo antes, no hacerlo durante una sesión compartida.
4. Si hay segundo portátil, repetir allí con su operador. Si no está disponible, el respaldo
   físico queda pendiente, aunque la demo principal funcione. #51 comprobará el ensayo conjunto.
5. `task docs:check` y `git diff --check` solo leen archivos. Para regresión de arranque,
   `uv run pytest -q tests/test_api_cli.py` crea un servidor local propio y temporales; se esperan
   cuatro tests correctos sin omisiones. Un puerto ocupado deja el ensayo pendiente.
6. Ante fallo, registrar el paso y mensaje sanitizado; no publicar pacientes, credenciales o
   trazas privadas. Los pasos de PowerShell deben comprobarse en Windows, no asumirse desde macOS.
