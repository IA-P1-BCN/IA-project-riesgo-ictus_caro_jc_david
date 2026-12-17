# Tasks

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

Plan conjunto de #34, #35, #36 y #37 autorizado por el usuario. Las casillas describen
implementación: solo se marcan tras verificar localmente el trabajo. Cada tramo es comprobable;
usar TDD, conservando el fallo esperado antes del código correspondiente. Las pruebas de la
API no usan CSV real. La regeneración auxiliar del EDA sobre entrenamiento se autorizó aparte.

## 1. Contrato y validez compartida (#35, soporte de #36/#37)

- [x] 1.1 Añadir `httpx` al grupo de desarrollo con `uv`, actualizar el lockfile y verificar
  instalación con `uv sync --frozen` y disponibilidad de `fastapi.testclient.TestClient`;
  no instalar globalmente ni modificar otros entornos.
- [x] 1.2 Escribir tests de validación por valor y extraer `validate_predictor_value` en
  `src/preprocess.py`, haciendo que el preprocesado existente lo reutilice sin cambiar sus
  reglas; comprobar todos los tests actuales de preprocesado y los nuevos casos de paridad.
- [x] 1.3 Crear esquemas Pydantic para petición única, respuesta y errores, reutilizando
  nombres/catálogos y el validador compartido. Verificar campos requeridos, `bmi: null`,
  rechazo de extras, textos numéricos, booleanos, no finitos y categorías inválidas; documentar
  el contrato exacto y los ámbitos de avisos en `docs/api.md`.

## 2. Carga y disponibilidad (#36, pruebas de #37)

- [x] 2.1 Crear fábrica de aplicación y ciclo de vida con carga real por `MODEL_PACKAGE_DIR`.
  Tests con cargador inyectado demuestran una sola carga, ausencia de carga al importar,
  interpretación documentada de rutas y conservación del estado entre peticiones.
- [x] 2.2 Implementar `GET /health` y estado sin modelo: probar 200 de vida, 503 en consulta
  válida sin paquete y ausencia de reintentos o modelo ficticio con configuración ausente,
  ruta inexistente, pieza dañada o incompatibilidad; documentar reinicio y límites de `/health`.

## 3. Consulta y privacidad (#36, pruebas de #37)

- [x] 3.1 Implementar `POST /predict`: construir una tabla de una fila con los diez campos,
  llamar a `src.model_package.predict` y adaptar exactamente una predicción. Verificar
  datos recibidos por el predictor, esquema 200, procedencia, igualdad con el umbral y separación
  de avisos; no reproducir preprocesado, probabilidades ni clasificación en la API.
- [x] 3.2 Implementar errores seguros 422/503/500: probar JSON roto, raíz inválida, claves
  adicionales privadas, validación antes de disponibilidad, excepciones sensibles y salidas
  defectuosas. Capturar logs/respuestas y comprobar ausencia de marcadores, rutas, trazas e inputs;
  documentar el significado de cada código en la guía.
- [x] 3.3 Serializar consultas al paquete por aplicación sin bloquear el bucle asíncrono;
  test concurrente demuestra que dos peticiones no entran a la vez en la sección protegida.
  Espías y snapshots demuestran que no se llama a fit, escritura de paquetes, CSV, selección
  de umbral o MLflow y que no cambian ajuste/archivos tras las peticiones.

## 4. Ejecución local e integración (#34, #36 y #37)

- [x] 4.1 Añadir `api/__main__.py`, tarea `api` con `desc`/`summary`, variable en `.env.example`
  y enlaces/estado del README dentro de su presupuesto. Verificar el comando real por
  subprocess con pacientes sintéticos, puerto local y proceso propios; documentar comandos,
  entrada completa, resultados esperados, efectos locales y cómo detenerlo.
- [x] 4.2 Ejecutar integración HTTP con paquetes scikit-learn y Keras generados por fixtures
  sintéticos, y con el paquete final versionado sobre un paciente inventado. Comparar contra
  la inferencia común y comprobar hashes y estadísticas inmutables; documentar paridad y no
  presentarla como evaluación de rendimiento.
- [x] 4.3 Completar y ejecutar el procedimiento numerado de `docs/api.md` desde la rama conjunta:
  arranque, health, consulta válida, 422 y cierre del servidor propio. Registrar evidencia real
  y límites en `PROJECT_LOG.md`, sin marcar validaciones no realizadas ni crear guías duplicadas.
- [x] 4.4 Ejecutar `task check`, validación OpenSpec estricta, revisión de whitespace/enlaces y
  Gitleaks separado de historial y archivos actuales/preparados con salida redactada. Conservar
  fallos de entorno/código diferenciados y verificar que el borrador original y el paquete
  final no han cambiado; informar de CI/revisión/Windows aún no verificados para esta entrega.

## Workflow follow-up

- La propuesta completa se revisa antes de implementar. La preparación de los documentos
  no equivale a aprobación de Caro, endpoints existentes ni tests HTTP ejecutados.
- Mantener las cuatro issues diferenciadas: #34 agrupa el servicio; #35 es contrato;
  #36, implementación; #37, pruebas. El usuario autorizó agrupar su desarrollo, no su cierre.
- Pedir autorización para commit, push y PR. Una publicación posterior debe explicar alcance,
  comprobaciones y límites; comentar en una PR puede notificar y dejar historial persistente.
- Caro revisa el commit que se publique y comprueba Windows nativo. No reutilizar la evidencia
  de Windows de #103 como si validara esta nueva API.
- La automatización de tarjetas no quedó acreditada por la auditoría inicial; no instalarla,
  mover tarjetas o modificar dependencias sin autorización específica.
- No archivar la propuesta ni cerrar issues desde esta tarea. Respetar el seguimiento de
  archivado del repositorio y la pausa de archivados que deba confirmar el equipo.
- No ejecutar ni repetir la evaluación real de #32 como prueba de la API. AGY sigue pausado.
