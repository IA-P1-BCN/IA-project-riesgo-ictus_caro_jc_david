# AGENTS.md

Guía para agentes y personas. Es un índice: lee solo la parte que necesita tu tarea.
Proyecto: clasificar pacientes con antecedentes de ictus (Keras, scikit-learn, MLflow, API).

## Fuentes de verdad

- **Enunciado:** [docs/SPECS_EXERCISE.md](docs/SPECS_EXERCISE.md). Alcance, niveles y evaluación.
- **Comportamiento del sistema:** `openspec/specs/`. Solo cambia archivando propuestas.
- **Trabajo pendiente:** issues y [tablero #80](https://github.com/orgs/IA-P1-BCN/projects/80).
  El estado del proyecto vive ahí, no en este fichero.

## Según la tarea

| Vas a… | Lee |
|---|---|
| consultar o cambiar un acuerdo del equipo (datos, artefactos, merge…) | [docs/agents/acuerdos.md](docs/agents/acuerdos.md) |
| crear rama, commit o PR | [docs/agents/workflow.md](docs/agents/workflow.md) |
| crear o mover issues, hitos o el tablero | [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md) |
| triar: etiquetas, tamaño, prioridad, dependencias | [docs/agents/triage.md](docs/agents/triage.md) |
| delegar la implementación en agy (y ahorrar tokens) | [docs/agents/executor.md](docs/agents/executor.md) |
| cambiar el comportamiento de `src/` o `api/` | [docs/agents/openspec.md](docs/agents/openspec.md) |
| entrenar, evaluar o registrar en MLflow | [docs/agents/ml-rules.md](docs/agents/ml-rules.md) |
| comprobar qué criterio de evaluación cubre una tarea | [docs/evaluacion.md](docs/evaluacion.md) |
| tocar datos, `.env`, credenciales o la base de datos | [docs/agents/security.md](docs/agents/security.md) |
| añadir un comando | `Taskfile.yml` (cada tarea con `desc` y `summary`) |

## Reglas críticas

1. **Nada de secretos ni datos reales de pacientes en Git.** `.env` no se sube; `.env.example`
   lleva valores ficticios; el CSV se descarga, no se versiona. gitleaks lo comprueba.
2. **El test se mira una sola vez.** Modelo y umbral se eligen con validación; semillas fijas.
3. **Nada de push directo a `main`** (lo bloquea GitHub). Ramas y commits convencionales; una
   aprobación humana por PR (el bypass de admin, solo urgencias). Los agentes nunca hacen merge.
4. **Cada persona hace commit de su propio trabajo.** El historial de commits se evalúa.
5. **`task check` pasa antes de abrir una PR.** CI ejecuta lo mismo.
6. **Un cambio de comportamiento empieza con una propuesta OpenSpec.** Si cambia un comando o
   el estado del proyecto, el `Taskfile.yml` y el `README.md` se actualizan en la misma PR.
7. **Pegamento en shell, lógica en Python.** Scripts con bash, `jq`, `curl` y `gh` en `scripts/`;
   el código de ML y de la API, en Python en `src/` y `api/`, con tests.
8. **Tramos verticales.** Una cadena de tareas dependientes es de una sola persona, de principio
   a fin; los relevos entre personas son los mínimos y explícitos. Revisa quien consume el trabajo.
   Al planificar o triar, asigna una tarea a quien hace sus bloqueantes (`task backlog:show`).
9. **Funciona igual en Windows, macOS y Linux.** El CI solo corre en Linux. En `src/` y `api/`:
   nada fuera de cp1252 (la consola de Windows no lo imprime; `>=`, no `≥`), ficheros con
   `encoding="utf-8"` y, al escribir, `newline="\n"`; rutas con `pathlib`; scripts con `bash`.
   `tests/test_portabilidad.py` lo comprueba; lo que toque consola o E/S se prueba en Windows.

Este fichero no pasa de 60 líneas (`task docs:check`). Lo que no sea crítico va a `docs/`.

## Comandos

`task` lista todo. `task --summary <tarea>` explica una. `task setup` prepara el entorno y los
hooks; `task check` es la puerta de calidad.
Notebooks: léelos con `task nb:read FILE=…`, nunca el `.ipynb` en crudo (imágenes en base64).
