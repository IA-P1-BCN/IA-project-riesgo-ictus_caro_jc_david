# Triaje: etiquetas, estimación y dependencias

Una issue está **triada** cuando tiene: 1 tipo, 1 `size:` (salvo historias), 1 `prio:`,
al menos 1 `area:`, 1 `nivel:`, hito, y sus dependencias enlazadas.
`task gh:triage` comprueba etiquetas e hito; `task gh:desbloquear` pone o quita `bloqueada`.
`task gh:bootstrap` crea todas las etiquetas.

## Etiquetas

| Grupo | Etiquetas | Regla |
|---|---|---|
| Tipo | `story` · `task` · `spike` · `bug` | exactamente una |
| Tamaño | `size:XS` <1 h · `size:S` ~2 h · `size:M` ~½ día · `size:L` ~1 día · `size:XL` | exactamente una (las historias, ninguna); **XL se divide** antes de empezar |
| Prioridad | `prio:alta` · `prio:media` · `prio:baja` | exactamente una; alta = bloquea a otros o a la entrega |
| Área | `area:datos` · `area:modelo` · `area:mlflow` · `area:api` · `area:docs` · `area:infra` | una o más |
| Nivel del enunciado | `nivel:esencial` · `nivel:medio` · `nivel:avanzado` | exactamente una (los niveles de entrega del enunciado); medio y avanzado solo cuando el esencial esté hecho |
| Estado | `bloqueada` · `necesita-info` | opcionales, se quitan en cuanto dejan de ser ciertas |

El tamaño mide **esfuerzo e incertidumbre**, no líneas de código. En duda, el mayor.
Una historia no lleva `size:`; su tamaño es la suma de sus tareas.

## Dependencias

Se usan las **dependencias nativas** de GitHub ("blocked by"), visibles en la issue y el tablero:

```sh
id=$(gh api repos/{owner}/{repo}/issues/<bloqueante> --jq .id)    # id de base de datos, no el #
gh api --method POST repos/{owner}/{repo}/issues/<bloqueada>/dependencies/blocked_by -F issue_id="$id"
gh api repos/{owner}/{repo}/issues/<n>/dependencies/blocked_by --jq '.[].number'   # ver
```

Mientras tenga un bloqueante abierto, la issue lleva `bloqueada`. Al cerrar o reabrir una issue,
la Action `desbloquear` la recalcula; `task gh:desbloquear` hace lo mismo a mano.
Una tarea se puede empezar si no tiene bloqueantes abiertos ni persona asignada.
**Asignación (regla 8):** una tarea nueva va a quien hace sus bloqueantes; si no puede ser, es un
relevo explícito y lo revisa quien lo recibe. `task backlog:show` lista los relevos.

## Comandos

```sh
gh issue edit <n> --add-label "size:S,prio:alta,area:modelo,nivel:esencial" --milestone "H2 · Red neuronal Keras"
gh issue list --label "nivel:esencial" --label "prio:alta" --state open
gh issue list --label task --search "no:assignee -label:bloqueada" --state open   # qué puedo coger
```

La última consulta se fía de `bloqueada`: pasa `task gh:desbloquear` antes si dudas.

Las etiquetas son la fuente de verdad. Los campos del tablero *Size* y *Priority* no se usan,
para no mantener dos veces el mismo dato.
