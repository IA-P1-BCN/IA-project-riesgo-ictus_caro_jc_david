# Riesgo de ictus · redes neuronales y MLOps

Prototipo que clasifica si un paciente ha tenido un ictus a partir de sus datos de salud,
con un informe de rendimiento centrado en el **recall** (solo un 5 % de positivos).
Enunciado completo: [docs/SPECS_EXERCISE.md](docs/SPECS_EXERCISE.md).

## Inicio rápido

```sh
# macOS / Linux
brew install go-task uv gitleaks shellcheck jq gh node
# Windows (winget viene con Windows 10/11; luego usa la terminal Git Bash)
winget install Git.Git Task.Task astral-sh.uv jqlang.jq Gitleaks.Gitleaks koalaman.shellcheck GitHub.cli OpenJS.NodeJS.LTS

task setup         # dependencias y hooks de git
task data:fetch    # descarga data/stroke.csv y verifica sha256
task data:describe # resumen del dataset en ~20 líneas
task data:split    # valida la reserva compartida; ver docs/particion.md
task eda:run       # EDA con ejecutor Python compartido; ver docs/eda.md
task model:baseline # baseline; model:threshold elige su umbral (#17)
task model:network # red densa Keras; model:compare la compara con el baseline
task model:train MODEL=red NAME=red-base # MLflow + paquete; mlflow:export → reports/
task model:tune # busca hiperparámetros de la red con Optuna (30 pruebas en MLflow)
task               # lista todos los comandos
task check         # puerta de calidad antes de una PR
```

## Estado

Seguimiento en el [tablero](https://github.com/orgs/IA-P1-BCN/projects/80).
Cobertura de cada criterio de evaluación: [docs/evaluacion.md](docs/evaluacion.md).

- [x] H1 · Datos, EDA y baseline: CSV verificado, partición 60/20/20 fija, preprocesado común
  y regresión logística, que detecta 44 de 50 ictus en validación.
- [x] H2 · Red Keras: red densa con Dropout, L2 y early stopping; detecta 45 de 50.
- [ ] H3 · MLflow: 37 ejecuciones y búsqueda con Optuna (mejor: `red-optuna`). Faltan desbalance
  (#30), regla de selección (#31) y la evaluación en test, una sola vez (#32).
- [ ] H4 · API local: sin empezar; `load_package` y `predict` ya sirven a FastAPI (#36).
- [ ] H5 · Informe y demo (entrega: 17/12, 23:00): depende de la evaluación en test.

## Documentación

| Para… | Ver |
|---|---|
| acuerdos del equipo | [docs/agents/acuerdos.md](docs/agents/acuerdos.md) |
| reservar y verificar las particiones | [docs/particion.md](docs/particion.md) |
| explorar entrenamiento y reproducir resultados | [docs/eda.md](docs/eda.md) |
| preprocesado compartido: contrato (#12) y uso | [spec](openspec/specs/patient-preprocessing/spec.md) · [guía](docs/preprocesado.md) |
| evaluar variación del baseline dentro de train (#18) | [guía de validación cruzada](docs/validacion-cruzada.md) |
| entrenar baseline o red y leer sus métricas | [baseline](docs/baseline.md) · [red densa](docs/red.md) |
| registrar experimentos en MLflow, buscar hiperparámetros y usar el paquete | [docs/experimentos.md](docs/experimentos.md) |
| contribuir: ramas, PR, issues y triaje | [workflow](docs/agents/workflow.md) · [issues](docs/agents/issue-tracker.md) · [triaje](docs/agents/triage.md) |
| reglas de modelado y MLflow | [docs/agents/ml-rules.md](docs/agents/ml-rules.md) |
| secretos y datos | [docs/agents/security.md](docs/agents/security.md) |
| agentes de IA y delegar en agy | [AGENTS.md](AGENTS.md) · [executor](docs/agents/executor.md) |

## Equipo

Carolay ([@carovasq](https://github.com/carovasq)) · Juan Carlos ([@jcxk](https://github.com/jcxk)) ·
David ([@davidlafuentem](https://github.com/davidlafuentem)). Factoría F5, Barcelona.
