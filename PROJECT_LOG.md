# Decisiones y aprendizaje del proyecto

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Registro breve de decisiones y evidencia; el estado del trabajo vive en las issues y el tablero.
Las guías contienen los procedimientos: no se duplican aquí.

## 09–10/12/2026 · Reserva reproducible (#14)

- Decisión: una partición estratificada persistida, no un reparto diferente por experimento.
  Se priorizaron más positivos en validación y test frente a una mayor muestra de entrenamiento.
- Identidad del CSV, configuración y pertenencias se verifican al cargar el manifiesto;
  no se transforma el dato original ni se elige una semilla mirando resultados de test.
- Evidencia inicial: 3066/1022/1022 filas, con 149/50/50 ictus registrados. Repetir el comando
  no cambia contenido ni fecha del manifiesto. Son controles de estratificación, no predicciones.
- La revisión inicial `1a434ae` pasó 66 tests locales y el
  [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48497027161).
  Las pruebas de permisos locales corresponden a macOS arm64, usuario no root; no a Windows.
- Reproducción y límites: [docs/particion.md](docs/particion.md).

## 10/12/2026 · Respuesta técnica a revisión de #64

- Se retira la importación directa innecesaria de NumPy en la partición; se usan listas,
  sin añadir dependencias ni modificar el lockfile compartido.
- Se conservan controles de enteros: `42.0 == 42` no significa que ambos sean enteros.
- El test de redondeo documenta el segundo reparto de las 12 filas restantes; la antigua
  expresión elevaba 3,0000000000000004 a 4. La regresión no depende de que 15 × 0,2 sea inexacto.
- La carrera de publicación del test es simulada, no una prueba de concurrencia real.
  La escritura sin reemplazo se conserva; los sistemas sin enlaces duros fallan sin sobrescribir.
- Se sustituye el diario operativo por este registro. La evidencia anterior permanece en
  [el historial publicado](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/blob/1a434ae/PROJECT_LOG.md).
  Las decisiones de uso de agentes se remiten a [acuerdos](docs/agents/acuerdos.md).
- Verificación local posterior: `task check` completo correcto, **69 tests**; incluye
  regresiones de metadatos decimales y error de enlaces duros no soportados (simulado,
  con publicación alcanzada). Gitleaks del historial y cambios preparados, sin hallazgos.
  No equivale al CI de una revisión nueva todavía no publicada ni a aprobación humana.

## 10/12/2026 · EDA e hipótesis (#8, #9 y #10)

- El EDA usa entrenamiento y reutiliza la reserva de #14. No imputa, entrena ni evalúa modelos.
  Las cifras y su interpretación se conservan en [docs/eda.md](docs/eda.md) y el resumen agregado.
- H-IMC-01 propone contrastar mediana general con grupos de edad; no es una mejora demostrada.
  Se formalizará en #12, con ajuste solo en entrenamiento y selección posterior en validación.
- La revisión inicial `f2ee687` pasó 72 tests locales y el
  [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48513824733).
- Revisión #65: añadir oráculos numéricos independientes, detectar resultados versionados
  desactualizados y suprimir desgloses sensibles, sin eliminar pacientes de entrenamiento.
- Ocultar solo la tasa de una categoría de un paciente no impide deducir su resultado por resta:
  cuando hay una categoría con menos de cinco, se omite el desglose de ictus de toda esa variable.
  Esta reducción de detalle no constituye una garantía general de anonimato.
- La evidencia operativa anterior permanece en
  [el historial](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/blob/f2ee687/PROJECT_LOG.md).
- #8 se reabrió con autorización de David. Los arreglos locales no cambian aprobación ni
  integración de #64/#65; esas etapas deben verificarse sobre la revisión publicada.
- Verificación local de la rama EDA tras los arreglos: `task check` completo, **80 tests**;
  Gitleaks del historial y cambios preparados, sin hallazgos. El test de privacidad falló
  antes del ajuste y el control de vigencia detectó el notebook sin resultados regenerados.
  Tras regenerar, pasan ambos. La figura revisada es legible y no publica el desglose sensible.
- Sin cambiar datos ni reservas: las pertenencias de la versión con listas coinciden con
  el manifiesto original; mediana, nulos, recuentos y correlaciones permanecen idénticos.

## 10/12/2026 · Reserva compartida y carga entre versiones (#14)

- David acepta la propuesta de Carolay: compartir solo el manifiesto de posiciones y
  permitir su lectura con otra versión de scikit-learn mediante aviso. La versión sigue
  registrando el entorno de generación; identidad, configuración e índices se validan antes
  del aviso. Esto no certifica compatibilidad de entrenamiento entre versiones.
- Se conserva la reserva existente, sin regeneración: SHA256
  `db4867b1a59dd43d96736815eec1223f5130b981ca6a3e48a46216fa75a4691a`, idéntico al registrado
  en los artefactos publicados de #65. Dos ejecuciones de `task data:split` conservan bytes,
  fecha e inodo, con 3066/1022/1022 filas. CSV intacto y excluido de Git.
- Regresión reproducida antes de corregir: cinco casos fallan por el rechazo de versión,
  incluida la comprobación de que un índice corrupto debe rechazarse por su propio motivo.
  Tras corregir pasan; se simulan versiones distintas, no se instalan versiones alternativas.
  Otra regresión demuestra que la regla anterior de Git excluía también el manifiesto.
- Verificación local: `task check` completo correcto, **83 tests**, macOS arm64, UID 501.
  La nueva política de Git permite solo el manifiesto y excluye CSV, otros JSON y temporales.
  No se ejecutan entrenamiento ni evaluación de test, ni se cambian dependencias o #65.
- Gitleaks sin hallazgos en el historial y en una copia de los 14 archivos de la corrección,
  incluidos cambios sin commit y el manifiesto, sin copiar el CSV. No es una garantía de
  ausencia absoluta de secretos ni un escaneo de cambios preparados para commit.
- Esta corrección no está publicada ni tiene CI propio todavía. Continúa pendiente de
  revisión humana; no se ha fusionado #64. Procedimiento: [guía](docs/particion.md).

## 10/12/2026 · Plan de corrección del EDA (#65)

- Alcance aprobado por David: UTF-8 explícito, límite de publicación de 30 pacientes,
  sin extremos de edad, dependencias directas y un ejecutor Python compartido por comando
  y pruebas. Los cálculos siguen en el notebook; no se amplía al preprocesado #12/#13.
- Incorporación local de #64 `e0156d3` iniciada sin commit, conservando ambas aportaciones
  en los conflictos de README y este registro. No hay conflictos pendientes, pero la
  combinación aún no es un commit ni equivale a integrar #64 en `main`.
- Entorno local preparado con `uv sync --frozen`. Pasan **94 tests** del estado combinado
  previo a las correcciones; esto no verifica todavía el fallo de Windows ni la política nueva.
  El primer `task check` se detuvo en la propuesta aún vacía; tras completar sus artefactos,
  `openspec validate --all --strict --no-interactive` pasa para las dos propuestas.
- Plan: [harden-eda-execution](openspec/changes/harden-eda-execution/proposal.md), con
  especificación, diseño y tareas pendientes. Todavía no se modifica el ejecutor ni el
  notebook, no se regeneran informes ni se llama a AGY. Sin commit, push ni cambios de PR.

## 10/12/2026 · Ejecutor único y correcciones del EDA (#65)

- Publicado primero `7b61345`: sincronización de #64 y plan OpenSpec, con revisión
  solicitada a Juan Carlos. Su [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48664306272)
  terminó correctamente. Esa revisión contiene el plan, no la implementación descrita aquí.
- Después se implementa localmente `src.eda.run_notebook`, única ejecución de celdas
  compartida por comando y pruebas. El notebook conserva los cálculos y no guarda salidas.
- Reproducidos antes del arreglo: huella distinta con lectura cp1252 y JSON escrito con
  bytes no UTF-8; recuentos de grupos pequeños y extremos de edad publicados; octavo eje
  oculto; cambio de ejecutor no detectado por el control de procedencia. Las regresiones
  pasan tras corregir cada mecanismo, con entradas válidas y datos sintéticos.
- Política aceptada por David para revisión del equipo: límite único de 30 y supresión del desglose
  de ictus de toda variable
  con grupos menores, sin mínimos/máximos laborales y sin mediana bajo 30. No se eliminan
  pacientes ni se promete anonimato; el historial y copias anteriores pueden conservar datos.
- NumPy y Matplotlib pasan a ser dependencias directas. uv conserva todas las versiones
  resueltas; también ajusta automáticamente la revisión de formato del lockfile de 5 a 3.
- Dos ejecuciones finales producen JSON y cuatro SVG idénticos. CSV y manifiesto conservan
  bytes, fecha e inodo; se mantienen 3066 pacientes, 149 ictus registrados, 139 IMC ausentes,
  mediana IMC 28,1 y las correlaciones anteriores. El CSV local es una copia verificada de
  solo lectura. Las figuras se revisan visualmente mediante PNG de los mismos objetos.
- `task check` local completo correcto: **105 tests**, incluidos 22 del ejecutor/EDA,
  en macOS arm64, usuario no root. La simulación cp1252 pasa; Windows nativo sigue pendiente.
  Gitleaks del historial y archivos de la corrección, incluidos los nuevos y sin CSV,
  sin hallazgos; no garantiza ausencia absoluta de secretos.
- Esta implementación queda sin commit ni push y no tiene CI propio. No se fusiona #64/#65
  ni se implementan #12/#13. Verificación y límites: [docs/eda.md](docs/eda.md).

## 11/12/2026 · Comprobación del origen del manifiesto (#14)

- El test del manifiesto compartido compara ahora su huella de CSV con la definición
  predeterminada de `scripts/data-fetch.sh`, sin duplicar esa constante ni necesitar el CSV.
- La regresión parte del manifiesto válido y simula únicamente una huella diferente de
  64 caracteres. Antes del ajuste no se rechazaba; después se detecta por el motivo esperado.
  La simulación no escribe el manifiesto real ni cambia las pertenencias.
- Se resumen los acuerdos sin estado de publicación de PR, quedando 56 de 60 líneas.
  Los créditos de esta entrega se concentran en la guía de partición, este registro y el
  historial; se conservan los créditos generales del equipo en el README.
- Verificación local: `task check` completo correcto, **84 tests**; tres casos específicos
  de manifiesto compartido correctos. Entorno macOS arm64, usuario no root. La guía recoge
  la comprobación sin CSV y sus efectos locales.
- Gitleaks sin hallazgos en historial y en los diez archivos de la corrección, sin copiar
  el CSV; no garantiza ausencia absoluta de secretos. Validación OpenSpec estricta correcta.
- Pendientes la confirmación de Juan Carlos y la aprobación formal. Estos ajustes aún no
  están publicados ni tienen CI propio. No se modifica la implementación local de #65.

## 11/12/2026 · Integración de la base y entrega de las correcciones (#65)

- Se conserva la implementación en `076109e` antes de incorporar `origin/main`, sin stash,
  descartes ni reescritura de historia. La base `4e6252f` ya contiene la integración humana de
  #64; no se realiza merge de la PR #65 ni se modifica `main`.
- Conflictos resueltos: README conserva los créditos generales de `main` y elimina el cierre
  individual; este registro conserva ambas entradas. La atribución del EDA sigue en su guía,
  notebook, este registro y commits, sin cierres repetidos en los documentos OpenSpec.
- La política de publicación se registra como propuesta pendiente de acuerdo del equipo,
  no como aprobación unánime. La guía explica su coste: se omite todo el desglose de ictus
  por trabajo debido a los siete casos de `Never_worked`. Se mantienen los tamaños de grupo
  y no se une esa categoría con `children` ni se implementa una regla de #12.
- Dos ejecuciones posteriores a la sincronización producen artefactos idénticos y conservan
  bytes, fecha e inodo del CSV y manifiesto. Las cifras generales, correlaciones, agregados
  permitidos y huellas de las cuatro figuras coinciden con la implementación previa; solo
  se actualiza la huella de las fuentes del notebook por las aclaraciones de texto.
- Verificación local completa: `task check` correcto, **106 tests**; OpenSpec estricto correcto,
  macOS arm64, usuario no root. La simulación cp1252 pasa; Windows nativo sigue pendiente.
- Publicación y nueva solicitud de revisión a Juan Carlos autorizadas. Los resultados locales
  no se presentan como CI de la revisión final hasta comprobar su ejecución remota.
