# Riesgo de ictus · redes neuronales y MLOps

Prototipo que clasifica si un paciente ha tenido un ictus a partir de sus datos de salud, con un informe centrado en el **recall** (solo un 5 % de positivos). [Enunciado](docs/SPECS_EXERCISE.md).

## Inicio rápido

```sh
# macOS / Linux
brew install go-task uv gitleaks shellcheck jq gh node
# Windows (winget viene con Windows 10/11; luego usa la terminal Git Bash)
winget install Git.Git Task.Task astral-sh.uv jqlang.jq Gitleaks.Gitleaks koalaman.shellcheck GitHub.cli OpenJS.NodeJS.LTS
task setup         # dependencias y hooks de git
task data:fetch    # descarga data/stroke.csv y verifica sha256
task data:describe # resumen del dataset; data:split valida la reserva compartida
task eda:run       # EDA con ejecutor Python compartido; ver docs/eda.md
task model:baseline # baseline; model:threshold elige su umbral (#17)
task model:network # red densa Keras; model:compare la compara con el baseline
task model:train MODEL=red NAME=red-base # MLflow + paquete; model:tune busca con Optuna
task api           # API local; configurar MODEL_PACKAGE_DIR como explica docs/api.md
task               # lista todos los comandos; task check es la puerta de calidad
```

## Modelo final y regla de selección

**La regla, fijada antes de mirar el test.** De los umbrales cuya **precisión llegue a 0.13** en
validación se toma el de **máximo recall**; a igual recall, el de mayor precisión. Decide el
recall de la clase positiva: no detectar un ictus cuesta más que una falsa alarma.

**Elegido `red-optuna`**: red densa de 32 unidades, Dropout 0.5, L2 7.3e-5, desbalance tratado con `class_weight`. La mejor de 43 ejecuciones. En validación detecta **45 de 50** ictus con precisión
0.1520: marca 296 pacientes de 1.022 y 251 están sanos. Con este modelo el umbral elegido es el
mismo (0.5137) para todo mínimo entre 0.10 y 0.15, así que el 0.13 no lo mueve. Evidencia en
[docs/experimentos.md](docs/experimentos.md). El test se mira una sola vez, en #32.

## El proyecto paso a paso (para aprender)

¿Sin experiencia en ML? [La guía didáctica](docs/aprendizaje.md) recorre el proyecto como un ciclo de desarrollo (SDLC) con datos: cada fase, sus decisiones, sus cifras y lo aprendido.

## Estado

[Tablero](https://github.com/orgs/IA-P1-BCN/projects/80) · criterios en [docs/evaluacion.md](docs/evaluacion.md).

- [x] H1 · Datos, EDA y baseline: partición 60/20/20 fija, preprocesado común y logística (44 de 50). H2 · Red Keras con Dropout, L2 y early stopping (45 de 50).
- [x] H3 · MLflow, Optuna y desbalance. **Test, una vez (#32):** recall 0,76, precisión 0,138, AUC 0,833 ([resultado](docs/evaluacion-final.md#resultado-de-la-evaluación-real)).
- [ ] H4 · API local (#34–#37): en revisión en la PR #106.
- [ ] H5 · Informe y demo: entrega y ensayo pendientes.

## Documentación

| Para… | Ver |
|---|---|
| particiones, EDA y validación cruzada dentro de train | [partición](docs/particion.md) · [EDA](docs/eda.md) · [CV](docs/validacion-cruzada.md) |
| preprocesado compartido: contrato (#12) y uso | [spec](openspec/specs/patient-preprocessing/spec.md) · [guía](docs/preprocesado.md) |
| entrenar baseline o red, y registrar en MLflow con su paquete | [baseline](docs/baseline.md) · [red](docs/red.md) · [experimentos](docs/experimentos.md) |
| acuerdos, ramas, PR, issues, triaje y agentes de IA | [acuerdos](docs/agents/acuerdos.md) · [workflow](docs/agents/workflow.md) · [issues](docs/agents/issue-tracker.md) · [triaje](docs/agents/triage.md) · [AGENTS.md](AGENTS.md) · [executor](docs/agents/executor.md) |
| reglas, evaluación final, secretos y datos | [ml-rules](docs/agents/ml-rules.md) · [evaluación #32](docs/evaluacion-final.md) · [security](docs/agents/security.md) |
| API local: arranque, contrato y verificación | [API](docs/api.md) |

## Equipo

Carolay ([@carovasq](https://github.com/carovasq)) · Juan Carlos ([@jcxk](https://github.com/jcxk)) · David Lafuente ([@davidlafuentem](https://github.com/davidlafuentem)). Factoría F5, Barcelona. API y su documentación: David, con asistencia de IA mediante OpenCode.
