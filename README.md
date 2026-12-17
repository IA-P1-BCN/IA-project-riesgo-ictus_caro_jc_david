# Riesgo de ictus · redes neuronales y MLOps

Prototipo educativo que clasifica antecedentes de ictus a partir de datos de salud.
No es un diagnóstico ni una predicción validada de riesgo futuro. [Enunciado](docs/SPECS_EXERCISE.md).

## Inicio rápido

Desde la raíz del repositorio, con Python 3.12. Herramientas en macOS/Linux con Homebrew:
`brew install go-task uv gitleaks shellcheck jq gh node`. En [Windows](docs/setup-windows.md), usar Git Bash.

```sh
task setup  # instala dependencias, activa hooks de Git y prepara MLflow local
task        # lista todos los comandos
task check  # pruebas y controles; no publica cambios
MODEL_PACKAGE_DIR=models/2026-12-16-red-optuna-4c5e184c task api
```

Abrir `http://127.0.0.1:8000/`: formulario local, **solo pacientes inventados**. Cada predicción servida
se guarda en SQLite; `task api:log` la consulta. No requiere CSV ni reentrenar. [API y PowerShell](docs/api.md).
Alternativa sin Python local: `task docker:run` ([Docker](docs/docker.md); descarga y construye la imagen).

## Modelo final y regla de selección

**Regla fijada antes del test:** máximo recall con precisión >= 0.13 en validación;
a igual recall, mayor precisión. Modelo elegido: **`red-optuna`**.
Configuración y validación: [experimentos](docs/experimentos.md). Umbral del paquete: **0,5137**.
**Test: 1.022 pacientes, 50 positivos reales; recall 76 % (38/50), precisión 13,8 %, F1 0,233 y AUC 0,833.**
[Informe, matriz y límites](docs/informe.md) · [evaluación única original](docs/evaluacion-final.md#resultado-de-la-evaluación-real).
El recall baja 10,6 puntos porcentuales respecto a entrenamiento; no se reajusta el modelo con test.

## Estado

[Tablero](https://github.com/orgs/IA-P1-BCN/projects/80) · criterios en [docs/evaluacion.md](docs/evaluacion.md).

- [x] H1 · Datos, análisis exploratorio y modelo base de regresión logística.
- [x] H2 · Red neuronal Keras comparada con el modelo base.
- [x] H3 · MLflow, Optuna, desbalance y evaluación única del test.
- [x] H4 · API local, Docker y SQLite; configuración Render integrada, URL pública aún sin evidencia.
- [ ] H5 · Informe, importancia y README disponibles; demo y ensayo cancelados, no realizados.
Los cierres de issues no prueban ejecución: [evidencias, excepciones y verificación final](docs/evaluacion.md).

## Documentación

| Para… | Ver |
|---|---|
| entender el proyecto paso a paso, sin experiencia previa | [guía didáctica](docs/aprendizaje.md) |
| particiones, análisis exploratorio y validación cruzada en entrenamiento | [partición](docs/particion.md) · [EDA](docs/eda.md) · [CV](docs/validacion-cruzada.md) |
| preprocesado compartido: contrato (#12) y uso | [spec](openspec/specs/patient-preprocessing/spec.md) · [guía](docs/preprocesado.md) |
| entrenar, registrar y explicar el modelo | [baseline](docs/baseline.md) · [red](docs/red.md) · [experimentos](docs/experimentos.md) · [importancia](docs/importancia.md) |
| acuerdos, ramas, PR, issues, triaje y agentes de IA | [acuerdos](docs/agents/acuerdos.md) · [workflow](docs/agents/workflow.md) · [issues](docs/agents/issue-tracker.md) · [triaje](docs/agents/triage.md) · [AGENTS.md](AGENTS.md) · [executor](docs/agents/executor.md) |
| reglas, evaluación final, secretos y datos | [ml-rules](docs/agents/ml-rules.md) · [evaluación #32](docs/evaluacion-final.md) · [security](docs/agents/security.md) |
| API: arranque, contrato, verificación, Docker y despliegue | [API](docs/api.md) · [Docker](docs/docker.md) · [Render](docs/despliegue.md) |

## Equipo

Carolay ([@carovasq](https://github.com/carovasq)) · Juan Carlos ([@jcxk](https://github.com/jcxk)) ·
David Lafuente ([@davidlafuentem](https://github.com/davidlafuentem)). Factoría F5, Barcelona.

API y actualización del README: David Lafuente, con asistencia de IA mediante OpenCode.
