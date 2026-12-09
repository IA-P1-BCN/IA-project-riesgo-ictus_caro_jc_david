# Flujo de trabajo

## Ramas

`main` es la rama de integración y de entrega. No se hace push directo: todo entra por PR.

Formato: `<tipo>/<issue>-<descripcion-corta>`, en inglés y en minúsculas.
Ejemplo: `feat/12-keras-baseline`, `docs/3-agents-index`.

Tipos: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `ci`, `perf`, `build`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/): `tipo(ámbito): descripción`.
El hook `commit-msg` lo comprueba (`scripts/check-commit-msg.sh`).

```
feat(model): añade red densa con dropout (#12)
fix(api): valida edad negativa en /predict (#18)
```

- Un commit = una tarea técnica (sub-issue), con su test y su código.
- **Cada persona hace commit de su propio trabajo.** El historial cuenta en la evaluación.
  Si un agente ayuda, añade el trailer `Co-Authored-By`, pero la persona es la autora.
- No se reescribe historia publicada (`push --force` a ramas compartidas, no).

## Pull requests

1. `task check` en verde en local.
2. Título en formato de commit convencional.
3. La plantilla de PR, rellena: qué aporta, cómo probarlo y `Closes #N`.
4. CI en verde y una aprobación de **otra** persona.
5. El merge lo hace una persona. Los agentes nunca hacen merge. La etiqueta `bloqueada` se
   actualiza sola al cerrarse issues (Action `desbloquear`).

`Closes #N` cierra la issue al hacer merge; `Refs #N` solo la enlaza (entregas parciales).

Cambios pequeños del mismo tema amplían una PR abierta en lugar de abrir otra.
Temas distintos, PR distintas.

## Qué se actualiza en la misma PR

| Si cambia… | Actualiza |
|---|---|
| un comando | `Taskfile.yml` (con `desc` y `summary`) |
| el inicio rápido o el estado de un hito | `README.md` |
| se cierra un hito | `docs/evaluacion.md` (la persona responsable del hito) |
| un acuerdo del equipo | el fichero de `docs/agents/` que corresponda |
| el comportamiento de `src/` o `api/` | una propuesta en `openspec/changes/` |

`README.md` es mínimo: inicio rápido, estado y enlaces. Las explicaciones van a `docs/`.
