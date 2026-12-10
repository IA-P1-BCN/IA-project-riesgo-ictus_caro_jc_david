# Ejecutor: delegar la implementación a agy

Los tres tenemos Antigravity, así que la implementación de tareas se puede delegar en `agy`.
agy carga `AGENTS.md` solo; no hace falta configurarlo.

## Reparto

| Quién | Hace |
|---|---|
| Persona (o agente planificador) | escribe la issue con criterios de aceptación y la tría |
| `task agent:exec ISSUE=N` | agy implementa la tarea en la rama actual |
| `task agent:review ISSUE=N` | agy, en contexto limpio, revisa solo el diff |
| Persona | revisa el diff, ejecuta `task check` y hace commit con su nombre (regla 4) |

## Qué se delega

- **Sí:** tareas `size:S` y `size:M` con criterios de aceptación claros.
- **No:** `size:XS` (hay coste inicial de contexto; no asumir una cifra fija), historias,
  `spike` y decisiones de diseño (modelo, umbral).
- `agent:exec` solo acepta issues abiertas `task`/`bug` de tamaño S o M; `FORCE=1` salta
  tamaño y tipo, nunca el estado.

## Modelo

`gemini-4-hydrogen-high` para ejecutar y `gemini-4-hydrogen-medium` para revisar.
**Hydrogen** porque está en los planes de los tres; el mismo modelo no garantiza resultados idénticos.
Se cambia en el equipo, no por libre. Para una tarea difícil, puntualmente:
`AGY_MODEL=gemini-4-hydrogen-xhigh task agent:exec ISSUE=12`.

## Reglas para agy

- Trabaja en la rama de la issue, nunca en `main` (el script lo comprueba).
- `--sandbox`; nunca `--dangerously-skip-permissions`. **El sandbox tiene red y tu `gh`:** agy
  solo puede ejecutar comprobaciones locales (lista en `scripts/agent.sh`), nunca `bash`, `task`
  a secas ni `gh`. Para probar un script nuevo: `ALLOW="bash scripts/<nombre>.sh"`.
- No hace commit, push ni merge. Termina con un resumen corto.
- Es un servicio en la nube: la regla 1 (sin secretos ni datos reales) aplica a lo que ve.

## Ahorro de tokens

1. **Entrada pequeña:** solo la issue; agy abre de `docs/` lo que su tarea necesita.
2. **Una pasada:** `agy -p`, sin conversaciones largas que reenvían todo el historial.
3. **La máquina primero:** `task check` antes de revisar; los errores de lint no cuestan tokens.
4. **Revisar el diff, no el repo,** y con menos esfuerzo (`medium`).
5. **Nunca leer un `.ipynb` en crudo** (las imágenes van en base64): `task nb:read FILE=…`.
   Tampoco el CSV entero: `head` o un resumen.
6. **Salidas largas** (entrenamiento, MLflow, `pytest -v`) por `tail` o `grep`.
7. **`AGENTS.md` estable:** cada cambio invalida la caché de prompts de todos; agrupad los cambios.
8. **Medir:** `.agent-usage.jsonl` registra consumo AGY, no GPT ahorrado. Los «evitados»
   estiman el recorte de notebooks (bytes/4), no ahorro neto entre modelos.

## Evidencia y límites

La llamada de #14 y el protocolo propuesto están en la [bitácora](../agy-token-log.md).
En este trabajo AGY queda pausado: no se ha demostrado ahorro neto. Esto no modifica
la configuración compartida ni afirma que el resto del equipo haya desactivado AGY.
