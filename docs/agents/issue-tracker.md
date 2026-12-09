# Issues, hitos y tablero (Scrum en GitHub)

Todo con `gh`. El repo se deduce de `git remote`.
Tablero: [IA-P1-BCN/projects/80](https://github.com/orgs/IA-P1-BCN/projects/80).

## Jerarquía

| Scrum | GitHub |
|---|---|
| Épica | **Hito (milestone)**: los 5 hitos del enunciado |
| Historia | **Issue** con etiqueta `story`, en el tablero y en un hito |
| Tarea técnica | **Sub-issue** de la historia, etiqueta `task` |
| Investigación | Issue con etiqueta `spike` |

Etiquetas, estimación y dependencias: [triage.md](triage.md).

Hitos (`task gh:bootstrap` los crea). **Entrega: 17/12/2026 a las 23:00.**
Objetivo: nivel medio completo; el avanzado, si da tiempo.

| Hito | Fecha límite |
|---|---|
| `H1 · Repo, tablero, EDA y baseline` | 11/12 |
| `H2 · Red neuronal Keras` | 14/12 |
| `H3 · Experimentos MLflow` | 15/12 |
| `H4 · API o app en local` | 16/12 |
| `H5 · README, informe y demo` | 17/12, 23:00 |

El backlog inicial vive en `.github/backlog.json` (fechas, historias, tareas y responsables).
`task backlog:show` lo resume; `task gh:backlog DRY=1` muestra qué crearía y `task gh:backlog`
lo crea. Después, la fuente de verdad son las issues.

## Criterios de aceptación

Cada historia lleva en su cuerpo **criterios de aceptación numerados y verificables**:
un comando `task …` o una ruta concreta, y el resultado esperado tras `→`.

```
1. `task test` → todos los tests pasan.
2. `curl -s localhost:8000/health | jq .status` → "ok".
```

Son la lista de revisión de la PR. La plantilla está en `.github/ISSUE_TEMPLATE/story.md`.

## Comandos

```sh
gh issue create --template Historia --milestone "H2 · Red neuronal Keras"
gh issue create --title "..." --label task --parent <historia>       # sub-issue
gh issue edit <n> --add-assignee @me                                   # reclamar
gh issue list --milestone "H2 · Red neuronal Keras" --state open
gh project item-add 80 --owner IA-P1-BCN --url <url-de-la-issue>
```

El tablero necesita el scope `project` en el token: `gh auth refresh -s project`.

## Estados del tablero

`Todo` → `In Progress` (al reclamar) → `Done` (la PR con `Closes #N` se mergea).
No se da por hecho que la automatización del tablero funciona hasta verla funcionar.
