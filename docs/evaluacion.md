# Evaluación: estado de cada criterio

Qué pide el [enunciado](SPECS_EXERCISE.md#evaluación), qué tareas lo cubren y dónde está la
evidencia. **La PR que cierra una tarea actualiza su fila aquí** (estado y evidencia).

Estado: ☐ pendiente · ◐ en curso · ☑ hecho. Números = claves de `.github/backlog.json`
(`task backlog:show`); se cambian por `#issue` al crear el backlog en GitHub.
Personas: C Carolay · J Juan Carlos · D David.

## Competencia principal: optimizar parámetros de IA

| Criterio | Tareas | Quién | Evidencia | Estado |
|---|---|---|---|---|
| Optimización de hiperparámetros | 7.7 búsqueda con Optuna (`task model:tune`) · 5.3 validación cruzada · 7.3 experimentos de la red | J · D | MLflow + `reports/experimentos.csv` + [docs/experimentos.md](experimentos.md) | ☑ (falta el informe) |
| Regularización: dropout, early stopping, L2 | 6.2 red · 6.3 curvas de pérdida | J | `reports/figures/network_loss.svg`, [docs/red.md](red.md) | ☑ |
| Métricas adecuadas (recall, F1, AUC) | métricas fijas en [ml-rules.md](agents/ml-rules.md) · 5.1 · 6.4 · 12.1 | C · D · J | MLflow, tabla comparativa, informe | ◐ definidas |
| Tratamiento del desbalance | 5.1 `class_weight` · 5.2 umbral · 7.4 sobremuestreo vs umbral | C | MLflow + justificación en el informe | ☐ |
| Elección del modelo justificada | 6.4 tabla · 7.5 regla en el README **antes** del test · 7.6 test una vez | C · D · J | README, MLflow | ◐ 6.4 hecha ([docs/red.md](red.md)) |
| Visualización de resultados y métricas | 3.1 EDA · 5.2 curva PR · 6.3 pérdida · 12.1 matriz de confusión · 12.2 importancia | D · C · J | `reports/figures/`, informe | ☐ |

## También se valoran

| Criterio | Tareas | Quién | Evidencia | Estado |
|---|---|---|---|---|
| Aplicar algoritmos de aprendizaje automático | 5.1 regresión logística · 6.2 red densa | C · J | `src/baseline.py`, `src/network.py`, MLflow | ☑ |
| Evaluar conjuntos de datos | 2.2 `data:describe` · 3.1 EDA · 3.2 conclusiones | J · D | notebook EDA | ☐ |
| Despliegue de aplicaciones (avanzado) | 8.2 FastAPI · 9.1 Docker · 11.1 Render | D · C | `task api`, URL pública | ☐ |

## Evaluación individual

| Criterio | Cómo lo cubrimos | Estado |
|---|---|---|
| Cada persona responde preguntas | 13.3 ensayo: cada una explica una parte que **no** hizo; J co-revisa las 3 decisiones (4.1, 6.1, 7.5) | ☐ |
| Historial de commits | cada persona hace commit de su trabajo (regla 4); sin squash merge ([acuerdos](agents/acuerdos.md)); revisar con `git shortlog -sn main` | ◐ reglas puestas |
