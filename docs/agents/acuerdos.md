# Acuerdos del equipo
Actualización de preprocesado: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

Se cierran en la reunión de arranque (15 min). Cada acuerdo, con su decisión al lado; si cambia,
se actualiza aquí en una PR. Hasta que un ☐ esté marcado, no se empieza lo que depende de él.

## Contratos de datos y código (bloquean el trabajo en paralelo)

- [ ] **Datos:** nombre `data/stroke.csv`; licencia comprobada (el repo es público) → 
- [x] **Preprocesado (4.1):** contrato #12 e implementación #13 integrados; estrategia elegida
      **`median`** para #16/#18 y el paquete usado por la API, revisado tras la tabla de #16. [Motivo y límites](../preprocesado.md#estrategia-elegida-para-el-modelado).
- [ ] **Partición:** propuesta 60/20/20 estratificada, semilla 42; manifiesto compartido, CSV excluido.
      Otra versión avisa, no rechaza. Falta Juan Carlos. [Guía](../particion.md).
- [ ] **Artefacto del modelo:** formato (modelo MLflow o `.keras` + preprocesado) y dónde vive el umbral → el umbral, dentro del paquete versionado (pre-acuerdo 15/12, anotado en #17); formato propuesto en #20, la casilla se marca al implementarlo en #27
- [ ] **Esquema de la API (8.1):** nombres de campos = columnas del dataset → 

## Métricas y selección (antes de mirar el test)

- [ ] **Publicación EDA:** propuesta de 30 pacientes, sin agrupar y sin extremos de edad.
      Pendiente de acuerdo del equipo. [Criterio y coste](../eda.md).
- [ ] **Regla de selección:** p. ej. «máximo recall con precisión ≥ X»; X = provisional 0.13 en #17 (validación, decisión educativa sin validez clínica); el definitivo lo fija #31
- [ ] **MLflow:** nombres de ejecución y etiquetas `author` y `model`; métricas fijas de ml-rules.md
- [ ] **Evidencia de los ≥5 experimentos:** servidor compartido (p. ej. DagsHub), una sola
      persona ejecuta todo, o capturas en el informe → 

## Git e historial (la evaluación mira los commits de cada persona)

- [ ] **Sin squash merge:** merge commit o rebase, para conservar los commits de cada persona
- [ ] **Ficheros compartidos:** en `Taskfile.yml` cada uno añade sus tareas en su bloque;
      `uv.lock` solo con `uv lock`, nunca a mano; dependencias nuevas, avisando
- [ ] **Notebooks:** una persona por notebook; nunca dos editando el mismo `.ipynb`
- [ ] **Revisiones:** ver «Revisión» abajo

## Organización

- [ ] **Sincronización diaria:** 10 min o asíncrona en el tablero; máximo 2 tareas en curso por persona
- [ ] **agy:** pendiente de acuerdo de equipo. David y Carolay mantienen sus llamadas pausadas
      (sin ahorro neto demostrado; Carolay no delega su implementación) y no la desactivan para
      los demás. Juan Carlos coordina el ajuste del script. [Evidencia histórica](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/blob/1a434ae/docs/agy-token-log.md).
- [ ] **Despliegue:** cuenta de quién, variables de entorno, y si TensorFlow cabe en la memoria
      del plan gratuito (comprobarlo antes del 14/12) → 
- [ ] **Hecho =** PR mergeada + criterios de aceptación tachados + tarjeta en Done + estado del README

## Revisión (decidido por Juan Carlos el 09/12; ☐ = pendiente de confirmar por el equipo)

- [x] **`main` protegida (ruleset «main protegida»):** todo entra por PR, con 1 aprobación y CI.
      Quien es admin puede saltarse aprobación y CI **solo desde una PR** (casilla «bypass»), y
      queda registrado: para urgencias, no como costumbre. El push directo está bloqueado para todos.
- [x] **Tramos verticales (regla 8 de AGENTS.md):** David, datos (EDA → contrato → preprocesado → partición), y luego
      test, API e informe. Carolay, modelado (baseline → red → `train.py` → experimentos → regla), y luego
      despliegue; además las tareas de Windows de cualquier tramo (decidido 16/12). Solo 3 relevos C↔D: partición → modelos, regla → test, API → despliegue
- [ ] **Revisa quien consume:** cada issue dice «Revisa: @…»
- [ ] **PRs apiladas dentro de tu tramo:** sigues sobre tu rama sin esperar el merge; se revisan en orden
- [ ] **Los 3 relevos se revisan en ≤ 2 h;** el resto, sin bloquear a nadie
- [ ] **7.5 + 7.6 en pareja:** regla y evaluación en test en la misma sesión
- [ ] **`task agent:review` antes de pedir revisión humana**, salvo con las llamadas pausadas; una PR escrita con agy la aprueba otra persona
- [ ] **`docs/evaluacion.md`:** lo actualiza la persona responsable del hito al cerrarlo, no cada PR
- [x] **Decisiones con Juan Carlos:** co-revisa sin bloquear los contratos de preprocesado (4.1) y
      del modelo (6.1) y la regla de selección (7.5); si no responde en 2 h, la PR sigue. Va al
      arranque. Hace 7.7 (hiperparámetros) y 5.3 (validación cruzada): la competencia principal
