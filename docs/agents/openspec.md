# OpenSpec: especificación antes que código

Usamos [OpenSpec](https://github.com/Fission-AI/OpenSpec) (`@fission-ai/openspec`; el paquete
npm `openspec` a secas es otro). Configuración: `openspec/config.yaml`. Los artefactos se escriben
en español; los títulos estructurales y SHALL/MUST, en inglés.

## Cuándo hace falta propuesta

| Sí | No |
|---|---|
| comportamiento de `src/` (preprocesado, entrenamiento, evaluación) | docs, README, `docs/agents/` |
| contrato de la API (`/predict`, `/health`, esquemas) | Taskfile, scripts, CI |
| el contrato del modelo (entradas, umbral, salida) | notebooks de exploración |

## Ciclo

```
propuesta (openspec/changes/<id>/) → issue con sus tareas → TDD → PR → merge → archive
```

1. Crear: skill `openspec-propose` (Claude: `/openspec-propose`; Codex: `$openspec-propose`).
2. Validar: `task spec:validate` (forma parte de `task check`).
3. Implementar las tareas de la propuesta con TDD: test en rojo, código, test en verde.
4. Tras el merge: `task spec:archive ID=<id>` en una PR pequeña.

## Reglas

- No edites `openspec/specs/` a mano: solo cambia al archivar.
- La issue de una historia con propuesta se cierra cuando la propuesta está archivada.
- Las decisiones con alternativas (modelo final, umbral) se justifican en `design.md` de la propuesta.
