# Tasks

## 1. Ejecutor compartido y texto

- [x] 1.1 Añadir tests unitarios sintéticos del ejecutor: orden, Markdown ignorado, espacio
  de variables independiente por ejecución, notebook intacto y parada ante errores con
  identificación de celda. Confirmar fallo por componente ausente, no por el entorno.
- [x] 1.2 Implementar `src/eda.py` con una única función de ejecución y entrada de módulo;
  sustituir los bucles del Taskfile y del fixture por llamadas a esa función. Verificar los
  tests unitarios y la ejecución del comando con datos sintéticos, sin otro bucle mantenido.
- [x] 1.3 Reproducir el error cp1252 con un fixture que confirme primero su texto y huella
  incorrectos sin UTF-8 explícito. Corregir lecturas/escrituras del notebook y pruebas;
  verificar texto, huella y contenido de figuras correctos con la simulación activa.
- [x] 1.4 Documentar en `docs/eda.md` el ejecutor único, su condición de código confiable
  y la diferencia entre simulación cp1252 y Windows nativo; actualizar README/Taskfile
  en la misma entrega y comprobar `task docs:check`. Sustituir referencias al worktree local
  por el uso del manifiesto compartido que llega en Git.

## 2. Publicación de grupos y figuras

- [x] 2.1 Añadir regresiones sintéticas que alcancen las salidas reales del EDA para grupos
  de 1, 7, 29 y 30 pacientes: supresión de recuentos/tasas de toda la variable si algún
  grupo es menor de 30, y publicación permitida cuando todos cumplen. Confirmar fallos
  por recuentos publicados, no por CSV o manifiesto inválidos.
- [x] 2.2 Aplicar un único límite de publicación en el notebook y usar los mismos agregados
  en JSON, figuras y texto. Retirar mínimos/máximos laborales y anular mediana bajo 30.
  Verificar que se conservan todos los pacientes y que los tests numéricos de train pasan.
- [x] 2.3 Cubrir siete y ocho variables en los ejes categóricos; ocultar solo ejes sobrantes.
  Verificar que la octava variable no desaparece y que la figura informa de la supresión.
- [x] 2.4 Actualizar notebook y `docs/eda.md` sin mantener edades extremas ni reglas antiguas
  de cinco pacientes. Explicar el cambio del JSON y que la reducción de detalle no garantiza
  anonimato ni borra publicaciones anteriores; comprobar coherencia de mensajes y docs.
  Registrar el umbral como propuesta en los acuerdos y explicar el desglose laboral omitido
  y la decisión de no agrupar categorías dentro de esta entrega.

## 3. Dependencias y procedencia

- [x] 3.1 Declarar NumPy y Matplotlib en `pyproject.toml` y actualizar `uv.lock` con uv.
  Revisar que se conservan las versiones resueltas compatibles y no aparecen actualizaciones
  ajenas al alcance; verificar `uv sync --frozen` e importaciones con el entorno resultante.
- [x] 3.2 Registrar la huella del ejecutor compartido y comprobarla junto a notebook,
  manifiesto, lockfile y figuras. Añadir regresión que detecte un ejecutor cambiado sin
  regeneración, partiendo de artefactos vigentes para no aceptar un fallo de preparación.

## 4. Integración local y evidencia

- [x] 4.1 Proveer una copia local del CSV aprobado sin imprimir registros; validar su
  identidad contra el manifiesto compartido. Ejecutar dos veces `task eda:run`, comprobar
  artefactos idénticos entre ejecuciones y CSV/manifiesto intactos. Conservar 3066 pacientes,
  149 ictus registrados, 139 IMC ausentes y mediana IMC 28,1 en entrenamiento.
- [x] 4.2 Ejecutar `task check`, revisar figuras y diff, y escanear secretos de historial y
  archivos de la entrega por separado con salida redactada. Registrar resultados y fallos
  previos reales en el log, distinguiendo macOS, simulación cp1252 y CI todavía no publicado.
  Verificar ausencia de conflictos pendientes y de entregables de #12/#13.

## Workflow follow-up

- #64 ya está integrada por una persona en `main`; #65 apunta a `main`. Incorporar esa base
  sin reescribir historia y verificar el diff resultante antes de publicar con autorización.
- La propuesta de publicación sigue pendiente de acuerdo del equipo. No se convierte una
  autorización de implementación en aprobación del equipo ni en autorización de merge de PR.
- Solicitar a Carolay verificación nativa de Windows; no afirmar que la simulación la sustituye.
- Publicación, solicitud de revisión y archive requieren sus autorizaciones y condiciones;
  el plan y las pruebas locales no equivalen a CI aprobado ni a merge.
