# Proposal

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Why

El baseline de #16 declara el umbral en 0.5 sin elegirlo, y con ese valor deja sin detectar a
11 de los 50 pacientes con riesgo del grupo de validación. La historia #15 no se cierra hasta
que ese umbral se elija con un criterio escrito, y `ml-rules.md` ya obliga a elegirlo con
validación: «modelo, hiperparámetros y **umbral** se eligen con validación».

El criterio existía a medias. `docs/agents/acuerdos.md` recoge «máximo recall con precisión
≥ X» con la X en blanco desde el 09/12, así que nadie podía aplicarlo. El equipo acordó el
15/12, sobre la curva medida, fijar **X = 0.13 de forma provisional** para #17, dejando el
valor definitivo a #31.

Sin esta decisión, cada consumidor del baseline elegiría su propio punto de corte: #24 no
podría comparar modelos con el mismo criterio y la API de #35 recibiría un umbral distinto
según quién la llame.

## What Changes

- Elegir el umbral **sobre el grupo `validation`** con la regla del equipo: máximo recall de
  la clase positiva entre los umbrales cuya precisión alcance el mínimo declarado y, entre
  empates, la mayor precisión. El desempate no es un detalle: sin él se elige un umbral con
  el mismo recall y peor precisión.
- Fijar el mínimo de precisión en **0.13**, declarado como **provisional** y como decisión
  educativa basada en validación, **no como garantía clínica**. No cierra ningún acuerdo.
- **Conservar 0.5 como valor por omisión.** El umbral elegido se aplica de forma explícita,
  nunca sustituyendo al predeterminado: la propuesta de #18 compara contra ese 0.5 y no puede
  cambiar bajo sus pies.
- Publicar la **curva precisión-recall de validación** mediante un comando que la regenera,
  en lugar de una tabla pegada en una PR. Quien dude de los números los reproduce.
- Dejar escrito que el umbral elegido **vivirá en el paquete versionado del modelo**, según el
  pre-acuerdo del equipo, sin implementar aquí ese paquete: es #20.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `baseline-training`: el umbral deja de estar prohibido de elegir y pasa a elegirse con una
  regla declarada sobre `validation`, conservando 0.5 como valor por omisión y añadiendo la
  curva precisión-recall reproducible como salida del baseline.

## Impact

- Implementación en **#17** (`src/threshold.py`, `task model:threshold`). Sin dependencias
  nuevas: `scikit-learn` ya aporta `precision_recall_curve`.
- Consumidores: #20 fija dónde vive el umbral elegido; #24 compara modelos con el mismo punto
  de corte; #31 sustituye la X provisional por la definitiva; #35 recibe el umbral dentro del
  paquete, no como parámetro de la petición.
- Acuerdos: anota la decisión provisional junto a «Regla de selección» **sin marcarla**, y el
  pre-acuerdo junto a «Artefacto del modelo» **sin marcarlo**. Los cierran #31 y #20.
- Relevo con #18: David mide la variación del baseline entre particiones. Mientras eso no
  exista, X = 0.13 descansa en una sola partición con 50 positivos y así se declara.
- Fuera de alcance: el valor definitivo de X y la regla en el README (#31), el paquete del
  modelo (#20), la validación cruzada (#18), la red de Keras (#19-#23), MLflow (#27) y
  cualquier mirada al grupo `test` (#32).
- Un umbral elegido en validación no acredita validez clínica ni autoriza a mirar el test.
  #15 se cierra con este cambio y su archivado, no antes.
