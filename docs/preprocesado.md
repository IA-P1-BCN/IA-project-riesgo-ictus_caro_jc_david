# Preprocesado compartido · #13

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Fuentes y límites

- Comportamiento: [contrato OpenSpec](../openspec/changes/define-preprocessing-contract/specs/patient-preprocessing/spec.md).
- Código y catálogo ejecutable único: [src/preprocess.py](../src/preprocess.py).
- Evidencia experimental previa e hipótesis H-IMC-01: [EDA](eda.md).
- Particiones: [guía de reserva compartida](particion.md); `src.split.load_split` valida
  el manifiesto sin regenerarlo. El preprocesador no lee archivos ni decide las particiones.

El catálogo procede de fedesoriano/Kaggle, versión 1. La
[descripción original](https://www.kaggle.com/api/v1/datasets/view/fedesoriano/stroke-prediction-dataset)
escribe `Govt_jov`; el contrato adopta `Govt_job`, contrastado en entrenamiento. No se
acepta la errata como alias ni se examina el test para completar categorías.

## Estrategia elegida para el modelado

Decisión revisada el **15/12/2026**, por indicación expresa de David: utilizar
**`bmi_strategy="median"`** en el baseline de #16 y su validación cruzada de #18.
El registro autoritativo de la elección es [Acuerdos del equipo](agents/acuerdos.md).
Crear el objeto mediante **`build_preprocessor(bmi_strategy="median")`**, de forma explícita
para que la configuración del experimento sea identificable, aunque coincide con el valor por defecto.
Esta decisión selecciona una alternativa ya implementada; no cambia el contrato ni el código.

La elección inicial de `age_tree`, registrada en el commit `c8bec80` de #68, se sustituye
por simplicidad tras la tabla del baseline comunicada por David como resultado de Caro en #16:

Recall, precision y F1 se refieren a `stroke=1`; los valores se expresan en escala de 0 a 1.

| Estrategia | Recall | Precision | F1 | ROC-AUC | Umbral |
|---|---:|---:|---:|---:|---:|
| `age_tree` | 0,7800 | 0,1403 | 0,2378 | 0,8418 | 0,5 |
| `median` | 0,7800 | 0,1408 | 0,2385 | 0,8418 | 0,5 |

Procedencia: captura facilitada por David el 15/12/2026, atribuida a la comparación de #16;
no se han reproducido las ejecuciones ni verificado su partición, configuración o identidad
de MLflow en esta entrega documental. Caro debe confirmar esos datos y enlazar la evidencia
reproducible en #16. Los valores muestran igual recall y ROC-AUC a la precisión presentada,
y precision/F1 ligeramente mayores con `median`; no equivalencia general o estadística.
No se ha medido el ahorro de recursos. El umbral 0,5 describe la tabla, no fija el de #18
ni el del modelo final. Se conserva la decisión anterior en el registro, sin reescribirla.

- **#16, entrenamiento del baseline:** ajustar el preprocesador solo con el train compartido;
  transformar validación con ese mismo objeto ya ajustado, sin aprender de validación/test.
- **#18, cinco rondas de validación cruzada:** separar primero los cinco grupos dentro de
  train. En cada ronda crear un preprocesador nuevo con `median`, ajustarlo solo con los
  cuatro grupos de entrenamiento y transformar el quinto sin reajuste. No imputar todo
  train antes de separar los grupos: los pacientes de comprobación influirían en las reglas.
  La mediana y las escalas se recalculan solo con esos cuatro grupos, nunca con el quinto.
- **Paquete y API:** para el modelo que se conserve, ajustar el preprocesador con todo el
  train compartido y entrenar el clasificador con su salida. Guardarlos juntos en #27.
  Su mediana y escalas son las de esa versión: no fusionar las de las cinco rondas ni
  copiar estadísticas históricas del registro. La API solo aplica `transform()` del objeto
  guardado, manteniendo las 22 columnas y su orden, sin aprender de pacientes nuevos.

`age_tree` sigue disponible como alternativa experimental y conserva sus respaldos
contractuales; no se elimina ni se modifica. Su menor MAE interno al estimar IMC no
demuestra mayor recall/F1 de ictus. Con `median`, la API no asigna IMC mediante grupos de edad:
usa la mediana aprendida de los IMC conocidos de entrenamiento cuando falta ese dato.
La elección no fija hiperparámetros de regresión logística, ponderación de clases ni umbral;
esas decisiones deben coordinarse con Caro antes de presentar resultados comparables.

Verificación documental de este acuerdo:
1. En la rama `docs/18-age-tree-agreement`, con Git, Bash y go-task disponibles, leer
   `docs/agents/acuerdos.md` y esta sección: deben identificar `median` como elección vigente,
   ajuste dentro de cada ronda y reutilización del objeto guardado en la API.
2. Desde la raíz ejecutar `task docs:check` y `git diff --check`: deben terminar sin errores.
   Solo comprueban documentación y formato; no entrenan, publican ni consultan pacientes.
3. Si hay una contradicción, corregir la referencia al acuerdo antes de consumirlo. Estos
   controles no demuestran mejora predictiva ni sustituyen las pruebas futuras de #16/#18.

## Entradas y categorías

`build_preprocessor()` crea un objeto nuevo, compatible con scikit-learn. `fit(X_train)`
aprende estadísticas; `transform(X)` prepara otros lotes sin reajustar. El consumidor debe
seleccionar entrenamiento **antes** del ajuste. El objeto no puede comprobar la procedencia
de cualquier DataFrame recibido.

El DataFrame contiene los diez predictores definidos por `FEATURES` en el código. `id`
es opcional y se ignora, `stroke` se separa previamente y las demás columnas se rechazan.
No se eliminan filas ni se modifica la entrada. Se rechazan columnas duplicadas y tablas vacías.

Edad: número finito no negativo. Glucosa e IMC: positivos y finitos. Hipertensión/cardiopatía:
0 o 1 numéricos. No se aceptan booleanos ni textos numéricos. Solo IMC admite `None`, `NaN`
o `pd.NA`. No se inventan máximos clínicos ni se recortan extremos. Los mensajes identifican
la columna y regla, sin imprimir filas o identificadores.

Las categorías se consultan en `CATEGORIES`, no se vuelven a descubrir en cada partición.
Se mantienen `Unknown`, `Other`, `children` y `Never_worked` sin agruparlas. One-hot significa
una columna 0/1 por etiqueta permitida. Una categoría permitida no observada durante `fit`
activa su columna y emite una advertencia por columna y llamada: representar no significa
haber validado el rendimiento en ese caso. Una etiqueta fuera del catálogo se rechaza.
No se cambian mayúsculas ni se quitan espacios silenciosamente.

La advertencia se solicita por columna y llamada, pero los filtros de Python pueden ocultar
mensajes repetidos con el mismo texto y procedencia. Otras bibliotecas también pueden
restablecer esos filtros: no se garantiza que una advertencia aparezca siempre una sola vez
por proceso. En una API o un bucle, **no contar consultas a partir de `stderr`** (el canal
de salida de avisos y errores). Para recogerlas de forma explícita por llamada:

```python
import warnings

with warnings.catch_warnings(record=True) as captured:
    warnings.simplefilter("always", UserWarning)
    output = preprocessor.transform(X)
```

El consumidor importa `warnings` y aporta el objeto ajustado y sus predictores. El contexto
restaura los filtros al salir; el preprocesador no impone filtros globales para forzar visibilidad.
Esta guía no implementa la captura en el paquete del modelo ni en la API de otras issues.

Para un consumidor que lea el CSV, cargar primero la reserva validada con `load_split()`;
leer el CSV como texto, seleccionar `raw.iloc[manifest["indices"]["train"]]`, separar
`stroke` y convertir a numéricos únicamente los predictores numéricos de esas filas antes
de `fit`. No deducir categorías o estadísticas mirando todas las particiones. La suite
comprueba este límite con una reserva sintética y centinelas en validación/test, conservando
los bytes y la fecha de sus archivos temporales. No usa datos reales.

## Mediana y salida

`bmi_strategy="median"` utiliza la mediana de IMC conocidos de entrenamiento; el ejemplo
20, 30 y 40 da 30. Si todos faltan, el ajuste falla. Los valores disponibles no se sustituyen.
`bmi_missing` siempre existe: 1 si el valor original faltaba, 0 si estaba disponible, incluso
si entrenamiento no contenía ausencias. No es una estimación del estado de salud.

Solo edad, glucosa e IMC se estandarizan, después de imputar: se resta su media y se divide
por su desviación poblacional de entrenamiento. Una constante usa escala 1. Las banderas
y el indicador de ausencia no se escalan.

Salida: matriz densa finita `float32`, 22 columnas. `get_feature_names_out()` expone el
orden: tres continuas, dos banderas, indicador de ausencia y los 16 indicadores del catálogo.
Cambiar el orden de entrada no cambia la salida. Un desbordamiento de `float32` es un
error, no una predicción. Se puede clonar el objeto para ajustar una instancia nueva dentro
de cada pliegue de validación cruzada; no preajustarlo con todo entrenamiento antes de CV.

La serialización local con `pickle` conserva el objeto ajustado sin filas originales.
**No cargar pickle ajenos:** pueden ejecutar código. La prueba usa solo un archivo propio
temporal, en la misma versión. No garantiza compatibilidad entre versiones. Empaquetado
de modelo, hashes y registro MLflow pertenecen a #27, no a esta entrega.

## Medianas por edad: qué se busca y qué demuestra

`bmi_strategy="age_tree"` busca intervalos contiguos usando solo edad e IMC conocidos de
entrenamiento. Un árbol de regresión pequeño decide cortes por semejanza de IMC, no por
ictus, género o identificador. Cada grupo aprendido tiene al menos 30 IMC conocidos.
Ese mínimo es operativo: no es el criterio de publicación del EDA ni una garantía clínica.

La búsqueda compara la mediana general con un máximo de 2, 3, 4 y 5 grupos, en cinco
pliegues internos con semilla 42. Cada paciente conocido se oculta una vez: su IMC se
conserva solo para medir la diferencia con la estimación. En cada pliegue se reajustan
cortes y medianas con los otros pacientes, sin el IMC ocultado. El error absoluto medio
(MAE) suma esas diferencias absolutas y divide por el número total de casos, en kg/m².
Los pliegues de distinto tamaño no pesan igual por accidente.

Se elige menor MAE; diferencias de hasta `1e-12` kg/m² son empate numérico y favorecen
menos grupos permitidos. Si no mejora la mediana general, vuelve a ella con motivo
«sin mejora interna». Si hay menos de cinco IMC conocidos, no inventa una comparación:
usa mediana y registra «muestra insuficiente». Edades constantes, IMC constante o falta
de soporte también pueden impedir una división útil. Un ajuste sin IMC conocido falla.

Después de elegir, se reajustan los intervalos con todos los IMC conocidos de entrenamiento.
Edades fuera del rango observado reciben la mediana del grupo extremo, no una extrapolación.
El intervalo izquierdo incluye su corte (`<=`) y el siguiente comienza por encima (`>`).
Los cortes no se redondean al transformar. Un IMC disponible se mantiene antes del escalado.

El objeto expone `bmi_groups_` (límites, mediana y soporte), `bmi_search_` (MAE por candidato,
configuración y motivo) y `bmi_median_`. En `bmi_search_` se distinguen:

- `selected_max_leaf_nodes`: el máximo de grupos elegido en la comparación interna.
- `effective_group_count`: grupos realmente utilizados tras el ajuste final; vale 1 para
  la mediana general, aunque `bmi_groups_` esté vacío porque no hay intervalos explícitos.
- `reason`: si se eligió un candidato por edad pero el reajuste real no divide, indica
  «reajuste final sin división», no solamente «menor MAE interno».

Por ejemplo, permitir hasta cinco grupos puede terminar en uno o dos. Es una aclaración del
diagnóstico: no cambia la selección, los cortes, las medianas ni la matriz transformada.
No se conservan las filas ni los valores ocultados.
La estrategia `median` no ejecuta la búsqueda; los dos métodos mantienen el mismo indicador
de ausencia, escala y orden de columnas. La búsqueda se repite al ajustar una instancia nueva,
por lo que debe ocurrir dentro de cada pliegue si se hace CV del clasificador.

**Límites:** se busca el mejor de los candidatos probados, no todos los agrupamientos posibles.
El MAE empleado para elegir no es una evaluación independiente. Ocultar IMC conocidos puede
no representar por qué faltan los reales; mejorar ese MAE no demuestra mejor detección de
ictus. La comparación posterior de clasificadores corresponde a Carolay, con validación,
sin consultar el test para decidir la imputación.

## Verificación paso a paso

1. **Versión:** rama `feat/13-patient-preprocessing`, creada desde `c583501` de `main`.
   Mientras no se publique, la revisión corresponde a los cambios locales de esa rama.
   `git status --short --branch` solo lee el estado; no descartar cambios de otras personas.
2. **Requisitos:** Python 3.12 y herramientas del README. `uv sync --frozen` prepara el
   entorno del lockfile, escribe `.venv/` y puede descargar dependencias. No requiere CSV,
   manifiesto real, MLflow, TensorFlow en ejecución ni servicios externos para estas pruebas.
3. **Pruebas dirigidas:** `uv run pytest -q tests/test_preprocess.py`. Deben pasar validación,
   catálogo, mediana, intervalos sintéticos, prevención de filtraciones, escalado y reutilización.
   Solo escriben temporales/cachés locales. No consultan pacientes reales ni el test reservado.
   Para los ajustes de diagnóstico y avisos, ejecutar
   `uv run pytest -q tests/test_preprocess.py -k 'final_group_diagnostic or general_median_reports or warning_filters'`:
   se esperan cuatro casos correctos. La selección interna se simula; el árbol del reajuste
   se ejecuta de verdad con datos sintéticos. Se verifican uno/dos grupos reales frente al
   máximo de cinco, los valores imputados esperados y la captura explícita por consulta.
4. **Ejemplo sintético:** ejecutar el siguiente bloque desde la raíz. No escribe artefactos,
   entrena clasificadores ni envía datos. Ajusta únicamente los dos preprocesadores con la
   tabla inventada en memoria. Esperado: `median (2, 22) [30.0, 30.0]` y
   `age_tree (2, 22) [20.0, 40.0]`. Es una demostración controlada, no un resultado real.

```bash
uv run python - <<'PY'
import numpy as np
import pandas as pd
from src.preprocess import build_preprocessor

x = pd.DataFrame({
    "age": [10.0] * 80 + [60.0] * 80 + [10.0, 60.0],
    "avg_glucose_level": [100.0] * 162,
    "bmi": [20.0] * 80 + [40.0] * 80 + [np.nan, np.nan],
    "hypertension": [0] * 162,
    "heart_disease": [0] * 162,
    "gender": ["Female"] * 162,
    "ever_married": ["No"] * 162,
    "work_type": ["Private"] * 162,
    "Residence_type": ["Urban"] * 162,
    "smoking_status": ["Unknown"] * 162,
})
for strategy in ("median", "age_tree"):
    p = build_preprocessor(strategy).fit(x)
    output = p.transform(x.tail(2))
    imputed = p.scaler_.inverse_transform(output[:, :3])[:, 2]
    print(strategy, output.shape, imputed.round(3).tolist())
PY
```

5. **Comprobación completa:** `task check` y
   `npx -y @fission-ai/openspec@2.3.0 validate --all --strict --no-interactive` deben pasar.
   npx puede consultar red/caché para OpenSpec. Son validaciones locales, no publicación,
   aprobación, merge o evaluación del test. El análisis de secretos del historial no sustituye
   el análisis de archivos nuevos o cambios sin commit antes de publicar.
6. **Si falla:** guardar el mensaje y confirmar rama, entorno y tipos del DataFrame.
   No borrar el manifiesto, cambiar categorías o relajar tests para forzar éxito. Ante
   categorías válidas no observadas, atender la advertencia y documentar cobertura;
   ante errores de esquema, corregir la entrada según el contrato, no inventar equivalencias.

## Evidencia y pendientes

Los resultados efectivamente ejecutados están en [PROJECT_LOG.md](../PROJECT_LOG.md).
Las pruebas son sintéticas y se ejecutan localmente en macOS arm64, usuario no root.
Linux/Windows y CI de una futura revisión publicada requieren su propia comprobación.
También se ha comprobado el ajuste y la transformación de las 3066 filas de entrenamiento
del CSV verificado, con ambas variantes y sin persistir pacientes o artefactos. Intervalos,
soportes y MAE interno observados están registrados únicamente en el registro del proyecto;
no son constantes de configuración ni deben copiarse a otro preprocesador.
Se ha revisado la elección a `median` según el acuerdo y la tabla comunicada arriba;
no se ha ejecutado ni reproducido una evaluación de validación/test en esta entrega documental.
La implementación no cierra por sí sola #13/#11: siguen pendientes revisión, publicación
autorizada, integración humana y archivado de OpenSpec.
