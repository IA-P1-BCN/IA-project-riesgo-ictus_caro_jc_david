# Proposal

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Why

#34 necesita una API local que entregue la clasificación del paquete ya entrenado, sin
duplicar su preprocesado ni depender de conocer si el clasificador es Keras o scikit-learn.
El contrato #20, su implementación #27, el paquete #100 y la preparación #103 ya están
integrados; las referencias pendientes del borrador anterior han quedado obsoletas.

## What Changes

- Completar el contrato HTTP de #35 y planificar conjuntamente implementación #36 y tests
  #37, dentro de la historia #34, como autorizó el usuario el 17/12/2026.
- Ofrecer `GET /health` y `POST /predict` para un solo paciente sintético, por omisión en
  `127.0.0.1:8000`, con `task api` como entrada de ejecución.
- Exigir los diez campos originales, incluido `bmi` explícitamente nulo cuando se desconoce;
  rechazar identificadores, resultado real, campos adicionales y umbral del cliente.
- Llamar a `src.model_package.load_package` una vez al arrancar y a
  `src.model_package.predict` al consultar. Los diez campos llegan a esa función; el
  preprocesador del paquete genera las 22 columnas que recibe el modelo.
- Declarar una respuesta única con `class`, `probability`, `version`, `threshold`,
  `threshold_provenance`, `warnings` y `patient_warnings`; separar avisos de consulta y paciente.
- Responder 422 por entrada inválida, 503 si falta un paquete utilizable y 500 por fallo
  interno, con mensajes sin datos del paciente, valores originales, rutas o trazas.
- Reutilizar la validación por valor del preprocesado mediante una función pública extraída
  sin cambiar sus reglas; no mantener otros catálogos ni estadísticas de preparación.
- Probar errores con dependencias controladas y la integración con paquetes propios y
  pacientes sintéticos. Ningún doble de prueba será un modo de funcionamiento de producción.

## Capabilities

### New Capabilities

- `local-prediction-api`: interfaz HTTP local, validación, carga del paquete y respuesta segura.

### Modified Capabilities

Ninguna: se consumen `patient-preprocessing` y `model-package` sin cambiar sus requisitos.
El rechazo HTTP de campos adicionales restringe lo que acepta el servicio; no cambia que
la función interna de inferencia ignore `id` ni su regla sobre el umbral del paquete.

## Impact

- Base inspeccionada: `6f4e384` de `origin/main`, con #103 fusionada y #32 cerrada. Esa
  integración no acredita por sí sola una evaluación real ni autoriza ejecutarla.
- Código previsto: `api/`, extracción mínima en `src/preprocess.py`, `tests/test_api.py`,
  `Taskfile.yml`, `.env.example`, README y guía `docs/api.md`.
- Reutilizar FastAPI, Pydantic y Uvicorn del lockfile. Añadir `httpx` al grupo de desarrollo
  para el cliente ASGI de tests: no está en el lockfile actual. Actualizarlo mediante `uv`,
  sin editar versiones a mano ni instalar herramientas globales.
- La incorporación de esas dependencias cambia la huella de `uv.lock` que conserva el EDA.
  El usuario autorizó regenerar sus agregados en un entorno aislado con entrenamiento
  verificado, sin entrenamiento de modelos ni evaluación del test. Se exige comparar antes
  de sustituir el informe: estadísticas y cuatro SVG idénticos; solo cambia la huella del lock.
- Se parte del borrador local de #35 que está en `Proyecto7_Stroke`, rama
  `feat/35-api-contract`; se conserva esa carpeta sin cambiar sus archivos ni su historial.
  Esta versión completa su contrato sobre la base actual, no mezcla su README/log antiguos.
- Sin formulario web, SQLite (#41), Docker, despliegue, entrenamiento, evaluación del test,
  búsqueda de modelos, recarga en caliente ni modificación de las piezas del paquete final.
- Revisora: Caro. La autorización de trabajo conjunto no publica, aprueba, archiva propuestas,
  cambia tarjetas ni cierra issues. El contrato sigue siendo una propuesta pendiente de revisión.
