# Riesgo de ictus · redes neuronales y MLOps

Prototipo educativo que clasifica antecedentes de ictus a partir de datos de salud.
No es un diagnóstico ni una predicción validada de riesgo futuro. [Enunciado](docs/SPECS_EXERCISE.md).

## Inicio rápido

Desde la raíz del repositorio, con Python 3.12. Herramientas en macOS/Linux con Homebrew:
`brew install go-task uv gitleaks shellcheck jq gh node`. En [Windows](docs/setup-windows.md), usar Git Bash.

```sh
# Preparar: instala dependencias, activa hooks de Git y prepara MLflow
task setup
task               # lista todos los comandos

# Comprobar: ejecuta pruebas y controles; no publica cambios
task check
```

**Usar la API:** `task api` con `MODEL_PACKAGE_DIR` ([guía](docs/api.md)) o, sin instalar Python, `task docker:run`
([Docker](docs/docker.md)). No requiere el CSV ni volver a entrenar. Usar solo pacientes inventados.
Formulario en `http://127.0.0.1:8000/` (y en la URL de Render). Cada predicción va a SQLite: `task api:log`.

## Modelo final y regla de selección

**Regla fijada antes del test:** máximo recall con precisión >= 0.13 en validación;
a igual recall, mayor precisión. Modelo elegido: **`red-optuna`**.
Configuración y resultados de validación: [experimentos](docs/experimentos.md).
La evaluación única del test ya se realizó; [resultado y límites](docs/evaluacion-final.md#resultado-de-la-evaluación-real).

## El proyecto paso a paso (para aprender)

[La guía didáctica](docs/aprendizaje.md) explica el proyecto sin exigir experiencia previa.

## Estado

[Tablero](https://github.com/orgs/IA-P1-BCN/projects/80) · criterios en [docs/evaluacion.md](docs/evaluacion.md).

- [x] H1 · Datos, análisis exploratorio y modelo base de regresión logística. H2 · Red neuronal Keras.
- [x] H3 · MLflow, Optuna, desbalance y evaluación única del test.
- [x] H4 · API local (#34–#37), Docker (#38, #39), despliegue en Render (#42, #43) y registro SQLite (#40, #41).
- [ ] H5 · Informe y demo: entrega y ensayo pendientes.

## Documentación

| Para… | Ver |
|---|---|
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
