# Evaluación: estado y evidencia de la entrega (#44, #47)

Actualización: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Se conserva el trabajo del equipo. El informe y el README reúnen los resultados de #45 y #46,
la regla de selección y las instrucciones de uso; las fuentes enlazadas conservan su procedencia.

☑ evidencia disponible · ◐ parcial o sin comprobación real · ☐ no realizado.
El [enunciado](SPECS_EXERCISE.md#evaluación) define los criterios; las issues y el
[tablero](https://github.com/orgs/IA-P1-BCN/projects/80) conservan el estado de gestión.
Un cierre en GitHub no prueba por sí solo ejecución, acuerdo o cumplimiento del enunciado.

## Competencia principal: optimizar parámetros de IA

| Criterio | Entregas y responsables | Evidencia y límites | Estado |
|---|---|---|---|
| Optimización de hiperparámetros | #33 Juan Carlos; #18 David | [Optuna: 30 pruebas](experimentos.md#búsqueda-de-hiperparámetros-con-optuna-33), [CV dentro de train](validacion-cruzada.md) y [CSV compartido](../reports/experimentos.csv); no otra evaluación independiente | ☑ |
| Regularización: dropout, early stopping, L2 | #21/#22 Juan Carlos | [Red y comparación](red.md), [curvas de pérdida](../reports/figures/network_loss.svg) | ☑ |
| Métricas adecuadas | #32 Juan Carlos (ejecución); #45 David (informe) | [Test, matriz y alarma train-test](informe.md); recall 38/50, muchas falsas alarmas; no utilidad clínica demostrada | ☑ |
| Tratamiento del desbalance | #16/#17/#30 Carolay; registro del equipo | [Comparación y decisión](experimentos.md#estrategias-de-desbalance-30): se mantiene `class_weight`; se declara el límite de comparar pérdidas de validación distintas | ☑ |
| Elección del modelo justificada | #23 Juan Carlos; #31 Carolay; #32 equipo | [Regla en README](../README.md#modelo-final-y-regla-de-selección), [ficha](../reports/final_selection.json), [evaluación única](evaluacion-final.md#resultado-de-la-evaluación-real). No se reajusta con test | ☑ |
| Visualización de resultados | #9/#45/#46 David; #17 Carolay; #22 Juan Carlos | [EDA](eda.md), [umbrales](baseline.md#umbral-elegido-17-16122026), [pérdida](../reports/figures/network_loss.svg), [matriz e importancia](informe.md); importancia exploratoria en validación, no causalidad | ☑ |

## También se valoran

| Criterio | Evidencia | Estado |
|---|---|---|
| Algoritmos de aprendizaje automático | [Logística](baseline.md) y [Keras](red.md), [comparación en validación](experimentos.md#resultados-en-validación-16122026) | ☑ |
| Evaluar conjuntos de datos | #6/#7 Juan Carlos; #9/#10/#14 David: [partición](particion.md), [EDA agregado de train](eda.md); CSV excluido de Git | ☑ |
| Despliegue de aplicaciones | [API local](api.md), [Docker](docker.md), [SQLite](api.md#registro-de-predicciones-en-sqlite-40-41) integrados. [Render](despliegue.md): configuración integrada por #109, sin URL ni prueba pública en esa PR al revisar | ◐ público no acreditado |

## Entrega documental y evaluación individual

| Requisito | Evidencia y situación | Estado |
|---|---|---|
| #44: informe y README | [Informe](informe.md) con métricas, matriz, importancia y diferencia train-test; [README #47](../README.md) con resultados, regla, uso y cinco hitos | ☑ documentación disponible |
| Presentación, demo y preguntas | [#48](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/issues/48), [#49](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/issues/49), [#51](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/issues/51): canceladas según comentarios de Juan Carlos, aunque GitHub las cierre como completadas. [Guion #50](demo.md) disponible; no acredita ensayo | ☐ cancelado, no realizado |
| Revisión grupal de aprendizaje | #51 propone revisar README y [aprendizaje](aprendizaje.md) en lugar de demo; no se ha aportado evidencia de esa sesión | ◐ propuesta |
| Historial individual | Historial Git disponible; autoría y asistencia declaradas. Revisar `git shortlog -sn origin/main`; no acredita comprensión individual por sí solo | ☑ historial; evaluación humana pendiente |

## Verificación y límites de cierre

Seguir la [comprobación del informe](informe.md#comprobación-del-informe), sin CSV, MLflow ni servicios reales.
No repetir test, entrenamiento o despliegue para comprobar esta documentación. El CI ejecuta `task check`
en las PR; sus resultados y la revisión humana se consultan en la PR del commit correspondiente.
El cierre documental no acredita URL/health público, revisión grupal, archivo OpenSpec o conciliación
del tablero. Para su estado actual, consultar las fuentes de gestión enlazadas arriba; no inferirlo
de una copia de sus estados en este documento. La automatización de tarjetas requiere verificación propia.
