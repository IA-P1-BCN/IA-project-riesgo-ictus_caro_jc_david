# Design

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Context

El baseline de #16 ordena bien a los pacientes (`roc_auc` 0.8418) pero reparte mal: con el
umbral declarado en 0.5 detecta 39 de los 50 positivos de validación. Mover el umbral no
cambia el modelo, solo dónde se corta su puntuación, así que hay margen real sin reentrenar.

La decisión no es técnica sino de criterio: cuántas falsas alarmas se aceptan por cada
paciente detectado de más. Por eso el equipo la cerró el 15/12 y aquí se registra con la
evidencia que la sostiene.

## Goals / Non-Goals

**Goals**

- Elegir el umbral del baseline con una regla escrita y reproducible, sobre `validation`.
- Publicar la curva precisión-recall de forma que cualquiera la regenere con un comando.
- Dejar intacto lo que ya consumen #16 y #18.

**Non-Goals**

- No se fija el valor definitivo de X: es #31.
- No se construye el paquete del modelo ni se persiste el umbral: es #20.
- No se mide la variación entre particiones: es #18.
- No se mira el grupo `test`, ni para elegir ni para comprobar.

## Decisions

### La regla: máximo recall con precisión ≥ 0.13, y mayor precisión entre empates

Medido sobre validación (1022 pacientes, 50 positivos, 4.89 %) con el baseline de #16
(`median`, `class_weight="balanced"`), contrastado con `compute_metrics` y reproducible:

| X | Umbral | Recall | Precisión | Detecta | Falsos positivos |
|---|---|---|---|---|---|
| 0.10 | 0.2688 | 0.9200 | 0.1029 | 46/50 | 401 |
| 0.12 | 0.3588 | 0.9000 | 0.1216 | 45/50 | 325 |
| **0.13** | **0.4269** | **0.8800** | **0.1366** | **44/50** | **278** |
| 0.14 | 0.4728 | 0.8400 | 0.1429 | 42/50 | 252 |
| 0.15 | 0.5987 | 0.6400 | 0.1517 | 32/50 | 179 |

X = 0.13 queda justo antes del precipicio: de 0.14 a 0.15 el recall cae de 0.84 a 0.64, diez
pacientes por un punto de precisión. Frente al 0.5 vigente, gana 5 detectados (39 → 44) a
cambio de 40 falsas alarmas más y 0.004 de precisión.

El desempate es parte de la regla, no un detalle de implementación. Varios umbrales alcanzan
el mismo recall máximo; sin desempate se toma el más bajo, que detecta lo mismo con peor
precisión. Con X = 0.13: sin desempate sale 0.3975 (278 → 294 falsos positivos), con él sale
0.4269.

### Alternativas descartadas, con sus números

**Máximo F1** (umbral 0.8134): recall 0.3200, precisión 0.2623, **16 de 50 detectados**.
Descartada por los datos. `ml-rules.md` fija el recall como métrica principal «sin hundir la
precisión», y esta hunde la principal para ganar 12 puntos de la secundaria: se dejarían
fuera 34 de los 50 pacientes con riesgo.

**Índice de Youden** (umbral 0.4269): recall 0.8800, precisión 0.1366, 44 de 50. No se
descarta por mala, sino por redundante: **da exactamente el mismo umbral** que la regla del
equipo con X = 0.13. Eso **no es una validación independiente**: las dos fórmulas se calculan
sobre los mismos 1022 pacientes y las mismas probabilidades, así que su coincidencia es
coherencia interna, no confirmación externa. Lo que sí descarta es que el umbral dependa de
la forma concreta de la regla. La validación cruzada de #18 **tampoco es confirmación
externa**: mide la variación interna del mismo grupo de entrenamiento, no el comportamiento
sobre datos ajenos. Confirmación externa solo la daría el grupo `test`, que se mira una vez
y en #32. Matices señalados por David al revisar la #76.

### X = 0.13 es provisional y no cierra el acuerdo

El acuerdo «Regla de selección» de `acuerdos.md` sigue sin marcar y lo cierra #31, donde la
regla se escribe en el README antes de mirar el test. Aquí se anota la decisión al lado de la
casilla, sin marcarla. Motivo: #31 decide con los cinco experimentos de #24 delante, no con
un solo modelo.

### El valor por omisión sigue siendo 0.5

El equipo lo acordó el 15/12 y hay un motivo concreto: `src/baseline.py` expone
`THRESHOLD = 0.5` como omisión de `compute_metrics`, `evaluate` y `run_baseline`, y el spec
propuesto de #18 declara 0.5 «la referencia predeterminada», identificando cualquier otro
valor como «otra configuración». Cambiar la constante movería en silencio las métricas de
David. El umbral elegido se suministra explícitamente.

### La curva se imprime, no se guarda

El requisito «Ejecución reproducible y sin efectos colaterales» prohíbe escribir artefactos, y
se respeta: el comando imprime la curva. Tres motivos además del contrato:

1. `reports/` está bajo la #73 (de David), y una de sus salidas es dejar de versionarla: una
   figura añadida hoy podría desaparecer mañana.
2. El informe es tramo de David según los tramos verticales de `acuerdos.md`.
3. Un comando que regenera la tabla vale más que una tabla pegada: la revisión de equipo del
   15/12 aprobó X = 0.13 sin que nadie reprodujera estos números.

### El umbral se publica con los decimales que reproducen sus métricas

Redondear a cuatro decimales rompe el resultado. Con `min_precision` 0.15 el valor publicado
0.5987 da precisión 0.1476 e **incumple el mínimo que la propia salida anuncia**; con 0.13,
0.4269 detecta 43 de 50 en lugar de 44. Por eso `choose_threshold` devuelve el umbral completo
y además `published_threshold`, el valor más corto que conserva recall, precisión y F1, que es
el que se imprime. Un test aplica el valor publicado y comprueba que reproduce lo anunciado.

Los umbrales completos tampoco son idénticos entre máquinas: en la revisión de la #76 el valor
de un macOS y el de este Windows difieren en el sexto decimal, aunque ambos detectan 44 de 50.
Publicar el valor que reproduce las métricas en cada máquina es más honesto que fingir un
número universal. Defecto detectado por David.

### El código vive en `src/threshold.py`, no dentro del baseline

`src/baseline.py` ya lo consumen #16 (cerrada) y la propuesta de #18. Un módulo nuevo que lo
importa deja ese contrato quieto y hace visible en el diff qué pertenece a #17.

## Risks / Trade-offs

- **Una sola partición.** 50 positivos: un paciente mueve el recall dos puntos. X = 0.13 es
  un valor redondo a propósito, para no ajustar a ruido. La variación interna la mediría #18,
  que hoy está cerrada sin implementación; aun con ella, seguiría siendo variación dentro del
  mismo entrenamiento. Mientras no exista, esta fragilidad se declara y no se disimula.
- **278 falsas alarmas.** De cada 100 avisos, 13 corresponden a pacientes con antecedentes
  de ictus observados. Es casi el triple que avisar al azar (4.89 %), pero sigue siendo un
  cribado: el aviso significa «revisar», nunca «diagnosticar». La columna `stroke` registra
  lo ya ocurrido, no un riesgo futuro.
- **Decisión educativa.** El umbral sale de un ejercicio de clase sobre un dataset público.
  No acredita validez clínica ni sustituye criterio médico.

## Migration Plan

Nada que migrar. `THRESHOLD` no cambia, la firma de `compute_metrics` y `evaluate` no cambia,
y #16 y #18 siguen midiendo igual. `src/threshold.py` y `task model:threshold` son añadidos.
