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
task               # lista todos los comandos
task check         # puerta de calidad antes de una PR
```

## Estado

Seguimiento en el [tablero](https://github.com/orgs/IA-P1-BCN/projects/80).
Cobertura de cada criterio de evaluación: [docs/evaluacion.md](docs/evaluacion.md).

- [ ] H1 · Repo, tablero, EDA y baseline (11/12)
- [x] H2 · Red neuronal Keras (14/12)
- [ ] H3 · Experimentos MLflow (15/12)
- [ ] H4 · API o app en local (16/12)
- [ ] H5 · README, informe y demo (entrega: 17/12, 23:00)

## Documentación

| Para… | Ver |
|---|---|
| acuerdos del equipo | [docs/agents/acuerdos.md](docs/agents/acuerdos.md) |
| reservar y verificar las particiones | [docs/particion.md](docs/particion.md) |
| explorar entrenamiento y reproducir resultados | [docs/eda.md](docs/eda.md) |
| preprocesado compartido: contrato (#12) y uso | [spec](openspec/specs/patient-preprocessing/spec.md) · [guía](docs/preprocesado.md) |
| evaluar variación del baseline dentro de train (#18) | [guía de validación cruzada](docs/validacion-cruzada.md) |
| entrenar baseline o red y leer sus métricas | [baseline](docs/baseline.md) · [red densa](docs/red.md) |
| registrar experimentos en MLflow y usar el paquete del modelo | [docs/experimentos.md](docs/experimentos.md) |
| contribuir (ramas, commits, PR) | [docs/agents/workflow.md](docs/agents/workflow.md) |
| issues, hitos y tablero | [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md) |
| etiquetas y triaje | [docs/agents/triage.md](docs/agents/triage.md) |
| delegar en agy | [docs/agents/executor.md](docs/agents/executor.md) |
| reglas de modelado y MLflow | [docs/agents/ml-rules.md](docs/agents/ml-rules.md) |
| secretos y datos | [docs/agents/security.md](docs/agents/security.md) |
| agentes de IA | [AGENTS.md](AGENTS.md) |

## Equipo

Carolay ([@carovasq](https://github.com/carovasq)) · Juan Carlos ([@jcxk](https://github.com/jcxk)) ·
David ([@davidlafuentem](https://github.com/davidlafuentem)). Factoría F5, Barcelona.
