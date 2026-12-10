# Tasks

## 1. Partición y contrato de entrada

- [x] 1.1 Escribir primero tests sintéticos de 60/20/20, repetibilidad, proporción positiva,
  cobertura y ausencia de solapamiento en `tests/test_split.py`; ejecutar pytest y registrar
  que fallan por la ausencia del componente, no por una preparación incorrecta del entorno.
- [x] 1.2 Implementar generación de índices en `src/split.py` sin preprocesado ni entrenamiento;
  verificar que pasan los tests de 1.1 y documentar entradas, salidas y redondeo en docstrings.
- [x] 1.3 Añadir tests y rechazo claro de entradas vacías, `stroke` inválido, clases insuficientes
  e identificadores repetidos o ausentes; comprobar que no se genera ningún resultado parcial.

## 2. Persistencia y reutilización

- [x] 2.1 Añadir tests y manifiesto con índices y metadatos de identidad; comprobar lectura,
  hash, versión, pertenencias y consistencia con el CSV, usando exclusivamente fixtures sintéticos.
- [x] 2.2 Cubrir idempotencia, CSV reordenado, cambios de configuración, JSON corrupto, índices
  repetidos, booleanos o fuera de rango; verificar rechazo sin modificar el manifiesto existente.
- [x] 2.3 Implementar escritura atómica sin reemplazo de un archivo existente y comprobar mediante
  un fallo de escritura controlado que se alcanza esa operación y no queda un manifiesto parcial.

## 3. Comando y verificación para el equipo

- [x] 3.1 Añadir `task data:split` con descripción y resumen, CLI y tests de salida y errores;
  verificar que no descarga datos ni muestra filas individuales y que acepta rutas de prueba.
- [x] 3.2 Crear `docs/particion.md` con autoría, asistencia de IA y pasos numerados: rama exacta,
  requisitos, preparación del CSV, comando, resultado esperado, repetición sin cambios y actuación
  ante fallos. Distinguir lectura, escrituras locales y acceso de red de `task data:fetch`.
  Enlazar la guía desde README y comprobar `task docs:check`.
- [x] 3.3 Registrar en los acuerdos la propuesta aprobada por David y el destino del manifiesto,
  sin atribuir aprobación al resto del equipo; verificar que README y notebook remiten a la fuente
  correspondiente sin mantener otro algoritmo o constantes de división.

## 4. Integración local

- [x] 4.1 Ejecutar `task check`, registrando resultados locales separados de CI; si falta un
  requisito, resolver el entorno y repetir en lugar de atribuir el fallo al código.
- [x] 4.2 Con el CSV verificado disponible localmente, ejecutar el procedimiento de la guía,
  comprobar tamaños y estratificación sin evaluar modelos, repetir sin reescritura y confirmar
  con `git check-ignore` que CSV y manifiesto no se publicarán.
- [x] 4.3 Revisar el diff y registrar trabajo, decisiones, checks y límites en el registro del
  proyecto; comprobar que no se incluyan datos de pacientes ni entregables de otras issues.

## Workflow follow-up

- Confirmación de Carolay y Juan Carlos pendiente; revisión por Carolay según #14.
- No ejecutar automáticamente commits, pushes, PRs, cambios de dependencias del tablero o merge.
- Tras revisión e integración autorizadas, archivar la propuesta según el procedimiento del equipo.
- Volver al EDA #8 utilizando únicamente entrenamiento y sin recalcular la división.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
