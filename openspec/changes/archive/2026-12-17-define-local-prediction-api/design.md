# Design

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Context

Ver motivación y alcance en [proposal.md](proposal.md), y comportamiento propuesto en
[la especificación](specs/local-prediction-api/spec.md). Se retoma el borrador parcial de #35
sin modificar su carpeta original. En la base `6f4e384` no existen `api/` ni `task api`.

Sí existen `src/preprocess.py`, `src/model_package.py`, el modelo final versionado y la
preparación de evaluación de #103. No se debe fabricar otra interfaz de inferencia ni
depender del estado de una base MLflow ajena. La extracción HTTP trabaja sobre recursos
ya disponibles; una revisión humana pendiente no se sustituye por pruebas sintéticas.

## Goals / Non-Goals

**Goals:** una frontera HTTP pequeña y verificable; carga única; errores privados; pruebas
independientes de TensorFlow para validación y fallos, más integración real con pacientes
inventados; contratos y fuentes de reglas únicos.

**Non-Goals:** no servir el formulario mencionado en el borrador anterior, no almacenar
pacientes ni predicciones, no implementar #41, Docker o despliegue. No evaluar datasets,
fijar otro mínimo de precisión, reentrenar ni volver a escribir el paquete final.

## Decisions

### 1. Separar frontera HTTP de inferencia

`api/main.py` expondrá una fábrica `create_app(...)`; `api/schemas.py`, los esquemas HTTP.
Importar esos módulos no carga un paquete ni arranca un servidor. El ciclo de vida de la
aplicación carga una única vez `src.model_package.load_package(Path(...))`.
`POST /predict` crea una tabla de una fila con los diez campos y llama a
`src.model_package.predict(package, frame)`. No accede directamente al clasificador.

La fábrica aceptará dependencias explícitas para pruebas: cargador y función de consulta.
Los valores predeterminados son siempre las funciones reales. No habrá variable de entorno,
opción de CLI ni respuesta de respaldo que active un predictor ficticio en producción.
Se prefiere inyección a condicionales `if model_kind` en las rutas: evita acoplar la API a
Keras y permite provocar fallos sin cargar modelos o consultar pacientes reales.

### 2. Carga explícita y estado no disponible

La ruta se recibe solo mediante `MODEL_PACKAGE_DIR`, interpretada al arrancar. Una ruta
relativa se documenta como relativa a la raíz del proyecto; una absoluta se conserva.
Sin variable o si falla la carga, el proceso arranca sin predictor y `/predict` responde 503
para entradas válidas. No se oculta el problema con un modelo de prueba ni se reintenta por
petición; corregir la configuración requiere reiniciar. `/health` mantiene 200 y solo vida.

`task api` ejecutará `uv run python -m api`, sin `mlflow:init`, lectura de `.env` automática,
descarga de modelos o acceso al CSV. `api/__main__.py` arrancará Uvicorn en
`127.0.0.1:8000`, con un proceso, sin recarga y con el registro de acceso desactivado.
La guía mostrará el comando con `MODEL_PACKAGE_DIR` para usar el paquete publicado.
La ruta no se duplica como constante predeterminada en Python y YAML.

Los errores de carga producirán únicamente un aviso fijo sin cadena de excepción ni ruta.
El aviso de commit del cargador existente no es un fallo: el código de carga y preprocesado
es compatible, y el modelo no se vuelve a entrenar para quitar ese aviso.

### 3. Una sola definición de validez por predictor

Los nombres y categorías proceden de `FEATURES`, `BINARY`, `CONTINUOUS` y `CATEGORIES` de
`src/preprocess.py`. Extraer `validate_predictor_value(name, value)` de las reglas ya
existentes y hacer que tanto `_validate` como los validadores HTTP la utilicen. Los tests
actuales del preprocesador deben seguir pasando sin cambios en su comportamiento.
No se cambia `PatientPreprocessor` de módulo ni se modifica el estado ajustado del pickle.

Pydantic define el objeto, los diez campos requeridos y el rechazo de campos adicionales.
Los validadores se ejecutan antes de cualquier conversión automática. La frontera HTTP
añade la exigencia de números JSON finitos: el único ausente permitido es `bmi: null`,
no los tokens `NaN`/`Infinity` o un desbordamiento numérico. No se acepta un texto numérico
ni `true` como bandera. Validar no calcula medianas, escalas o columnas preparadas.

Alternativa descartada: copiar los catálogos y las comprobaciones en la API. Aunque hoy
coincidieran, mañana permitirían pacientes distintos en entrenamiento e inferencia.

### 4. Respuesta HTTP plana con dos ámbitos de advertencias

La respuesta interna ya implementada tiene `predictions`, una lista por filas. La capa HTTP
comprueba que haya exactamente una predicción y adapta esa fila al siguiente contrato:

```json
{
  "class": 1,
  "probability": 0.6,
  "version": "synthetic-example",
  "threshold": 0.5,
  "threshold_provenance": {"default": true},
  "warnings": [],
  "patient_warnings": ["IMC estimado con lo aprendido en entrenamiento"]
}
```

**Ejemplo de estructura inventado**, no resultado del modelo final ni evidencia clínica.
En ejecución, `class` y `probability` vienen de la única fila de `predictions`; `version`,
`threshold`, `threshold_provenance` y `warnings`, de la respuesta general. Los avisos de la
fila se renombran a `patient_warnings`. No se transmite `row` porque solo hay una entrada,
ni `model_kind`, porque no debe condicionar a quien consume la API.

Un esquema de salida estricto detecta valores o estructura inválidos. La API no recalcula
clases ni redondea probabilidades o umbrales; preserva la regla de igualdad del paquete.
Se conservan ambos ámbitos de avisos aunque solo haya un paciente, para no atribuirle un
aviso general. Se descarta devolver toda la lista interna: implicaría una API por lotes que
no forma parte de este alcance.

### 5. Errores sanitizados antes de registrar o responder

Formato común: `{"error":{"code":"...","message":"...","fields":[]}}`.
422 usa `invalid_request`; 503, `model_unavailable`; 500, `internal_error`.
Los mensajes son textos propios fijos y comprensibles. `fields` contiene solo nombres que
pertenezcan a `FEATURES`, o `$`. Ni los nombres adicionales arbitrarios ni los valores de
`RequestValidationError.errors()` se copian al cliente o al log.

La validación de la petición sucede antes de consultar el estado del paquete: una entrada
inválida nunca se oculta tras un 503. La ruta envuelve los fallos de inferencia y de validación
de la salida, devolviendo un error fijo sin relanzarlos con su mensaje original al servidor.
Un manejador de errores no controlados mantendrá esa misma política para las rutas propias.
No se usa `logger.exception`, ni `debug=True`, ni middleware que registre cuerpos o consultas.

### 6. Concurrencia y estado del modelo

Se serializarán las consultas al paquete dentro de cada instancia de aplicación, protegiendo
el uso de `warnings.catch_warnings` y la inferencia compartida. Un bloqueo por aplicación
es suficiente para este servidor local de un proceso; no se promete sincronización entre
procesos ni escalado. El trabajo síncrono no debe bloquear el bucle asíncrono de FastAPI.

La protección no evita que otro programa modifique el objeto: las pruebas comprobarán que
las peticiones no llaman a `fit`, `write_package`, selección de umbral, lectura de CSV o MLflow.
Los hashes del paquete y estadísticas del preprocesador se conservan tras las consultas.

### 7. Pruebas independientes y pruebas de integración

- `tests/test_api.py`: cliente ASGI con contexto de vida real; dobles controlados para contar
  cargas, comprobar entradas exactas y provocar fallos. Añadir `httpx` a dependencias de
  desarrollo mediante `uv`; el lockfile actual no lo incluye.
- Tests de validez compartida: todos los catálogos, límites, tipos, nulos y conservación del
  comportamiento de `_validate` tras extraer el validador público.
- Integración: paquetes pequeños scikit-learn/Keras generados exclusivamente con fixtures
  sintéticos, reutilizando helpers existentes; verificar la igualdad con la inferencia común.
- Paquete final versionado: consulta con un paciente inventado, sin abrir datasets, comparada
  con `predict` sobre esa misma entrada. Medir paridad, no rendimiento ni validez clínica.
- Subprocess/puerto local aislado: arrancar `task api` en un grupo propio, consultar `/health`
  y `/predict`, terminar solo el proceso de prueba y conservar salida sanitizada. No detener
  servidores ajenos; si el puerto está ocupado, comunicarlo en vez de matar procesos.
- Capturar logs y respuestas con marcadores ficticios privados para comprobar que no aparecen.
  Cubrir JSON mal formado, raíz errónea y salidas defectuosas, no solo el camino correcto.

La dependencia de desarrollo cambia `uv.lock`, cuya identidad figura en el informe EDA.
Como soporte autorizado, se regenera ese informe en una carpeta aislada con el CSV verificado
y el manifiesto compartido. Se lee el CSV para comprobar identidad, pero el EDA solo analiza
entrenamiento; no se entrena ni evalúa un modelo. Solo se acepta actualizar el JSON si la
única diferencia es `uv_lock_sha256` y los cuatro SVG siguen siendo idénticos byte a byte.
Esto no cambia la política de pruebas de la API: sus pacientes y datasets son sintéticos.

## Risks / Trade-offs

- `/health` no certifica disponibilidad del modelo: la guía lo destacará y las pruebas
  comprobarán 200 de vida junto a 503 de predicción cuando corresponda.
- Pickle ejecuta código al cargar: solo se configuran paquetes propios de procedencia conocida;
  la petición jamás aporta rutas. No convertir esto en un servicio público sin otro análisis.
- La extracción de validación toca código compartido: mantener semántica y ejecutar toda la
  suite, además de paridad entre el validador del preprocesado y la frontera HTTP.
- Serializar consultas limita rendimiento: aceptable para una demo local; no prometer capacidad
  de producción ni añadir infraestructura de colas sin necesidad.
- No se ha comprobado Windows de esta nueva entrega: Caro deberá verificar el commit publicado
  correspondiente. Simular cp1252 localmente no equivale a Windows nativo.
- La auditoría de preparación de automatización no encuentra `.github/personal-github.json`:
  no se presume gestión automática de tarjetas. Instalarla o cambiar estados requiere otro
  acuerdo y autorización; no se añade a la entrega de API.

## Migration Plan

1. Revisar esta propuesta completa, sin archivar ni presentar las cuatro issues como cerradas.
2. Implementar localmente contrato, API y tests en la rama conjunta autorizada, con TDD.
3. Añadir `docs/api.md`, enlace en README, `.env.example` y tarea `api`; registrar resultados
   observados y limitaciones en el log existente, sin copiar conversaciones personales.
4. Antes de publicación, revisar diff, escanear secretos de archivos actuales y del historial
   y pedir los permisos correspondientes. Caro revisa la entrega.
5. Si se detecta un fallo local, detener solo el servidor propio y conservar la configuración
   y la evidencia; no borrar datos o reentrenar. El paquete versionado permanece intacto.

## Verification

Durante planificación, comprobar solo los documentos con `task spec:validate`, validación
estricta del cambio, `task docs:check` y `git diff --check`. No confundirlos con pruebas HTTP.
El procedimiento que deberá documentarse al implementar será:

1. En `feat/34-local-prediction-api`, preparar con `uv sync --frozen`. Escribe el entorno local
   y puede descargar dependencias; no usar CSV real ni cambiar otros entornos.
2. `uv run pytest -q tests/test_api.py`: se esperan pruebas HTTP sintéticas e integración
   con paquetes propios. Sus temporales no escriben registros de pacientes ni MLflow del equipo.
3. Desde la raíz, `MODEL_PACKAGE_DIR=models/2026-12-16-red-optuna-4c5e184c task api`:
   se espera escucha local. Carga el paquete y usa memoria; no consulta el test reservado.
4. En otra terminal, `curl -s http://127.0.0.1:8000/health`: se espera `{"status":"ok"}`.
   Es una comprobación de vida, no una evaluación del modelo.
5. Enviar al servidor el paciente sintético documentado en `docs/api.md` con los diez campos:
   esperar 200 con el esquema especificado. Cambiar edad por texto: esperar 422 sin ese texto
   en la respuesta. Esta petición local realiza inferencia, pero no registra ni entrena.
6. Detener con Ctrl+C el servidor propio. `task check` debe pasar completo; registrar el
   resultado real, el commit y las limitaciones. Ante fallo, conservar salida sin datos privados,
   identificar si es entorno o código y no sustituir el paquete para obtener un resultado favorable.

La implementación y su procedimiento ejecutable se describen en `docs/api.md`; los resultados
observados se registran allí y en `PROJECT_LOG.md`, separados de los resultados esperados.
