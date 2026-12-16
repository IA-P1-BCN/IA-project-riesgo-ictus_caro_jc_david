# Design

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Context

Ver motivación y alcance en [proposal.md](proposal.md), y comportamiento propuesto en
[la especificación](specs/patient-preprocessing/spec.md). La base inspeccionada es `fd53959`:
ya existen `src/split.py`, `src/eda.py`, un manifiesto compartido y tests sintéticos;
no existe `src/preprocess.py`. pandas, NumPy, scikit-learn y pytest están disponibles.

David ha elegido catálogo fijo con rechazo de valores ajenos y ha pedido incluir ambas
imputaciones, buscando grupos de edad por semejanza de IMC, no por cortes arbitrarios.
El algoritmo y los límites de búsqueda descritos aquí son propuesta técnica para revisión
de Caro y co-revisión de Juan Carlos; no se atribuye al equipo una aprobación inexistente.

## Goals / Non-Goals

**Goals:** un objeto de preprocesado ajustable y reutilizable por consumidores distintos;
pruebas numéricas independientes; experimento interno de imputación reproducible y acotado.

**Non-Goals:** entrenar clasificadores, elegir ganador por recall, integrar MLflow/API o
implementar experimentos de Carolay. La comparación de imputación no selecciona el modelo
final ni autoriza a examinar el test. No se toca el CSV, la reserva o el notebook del EDA.

## Decisions

### 1. Catálogo documentado, no inferido de particiones reservadas

Fuente consultada: [fedesoriano, versión 1](https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset),
apartado Attribute Information, accesible mediante la
[API pública de metadatos](https://www.kaggle.com/api/v1/datasets/view/fedesoriano/stroke-prediction-dataset).
Consulta del 11/12/2026; no se descargó otra versión del CSV para definir categorías.

La descripción enumera las cinco variables categóricas del contrato. Contiene `Govt_jov`
en `work_type`; entrenamiento contiene `Govt_job`, como ya recogía el EDA.
Se adopta explícitamente `Govt_job` como etiqueta del contrato y se conserva la discrepancia
de procedencia. No se acepta `Govt_jov` como alias automático ni se afirma que la fuente
haya corregido su texto. Las otras etiquetas mantienen escritura y capitalización originales.

Fuente normativa del catálogo y orden propuestos: especificación de este cambio.
En #13, las constantes ejecutables vivirán solo en `src/preprocess.py`; validador,
codificador, advertencias y nombres se derivarán de ellas. No habrá una copia independiente
en notebooks o API. La especificación seguirá siendo el contrato revisado, no evidencia
de que ya esté implementado.

Alternativas descartadas: descubrir categorías en el CSV completo (usa información reservada),
crear pacientes artificiales para incluir categorías (altera la distribución) y crear un
indicador «no visto» sin ejemplos (no enseña al modelo el significado de una categoría).

### 2. Interfaz pequeña y validación antes de cualquier aprendizaje

Propuesta para #13: `build_preprocessor(bmi_strategy="median")` devuelve un estimador
compatible con `fit(X_train)`, `transform(X)` y `get_feature_names_out()`.
La otra opción será `bmi_strategy="age_tree"`; valores distintos fallarán explícitamente.
Se usarán componentes compatibles con scikit-learn, sin depender de TensorFlow.

Entradas: DataFrame con los diez predictores del contrato; `id` opcional se ignora.
El consumidor separa `stroke`, carga `src.split.load_split()` y selecciona por posiciones
con `.iloc` antes de llamar a `fit`. El preprocesador no recibe rutas de CSV ni genera índices.
No puede certificar por sí solo que un DataFrame procede de train: es responsabilidad del
consumidor, comprobada con fixtures centinela. Para validación cruzada del clasificador se
crea y ajusta una instancia nueva dentro de cada pliegue, nunca sobre todo train previamente.

Aceptar números Python/NumPy, no booleanos ni textos numéricos. `None`, `NaN` y `pd.NA`
en IMC se normalizan internamente como ausencia, sin modificar el DataFrame original.
No se añaden máximos clínicos no documentados ni se recortan extremos. Los nulos de otras
columnas o categorías fuera del catálogo son errores, no imputación adicional implícita.
La lectura del CSV y su conversión a esos tipos corresponden al consumidor.

Ante fallos: `ValueError` con columna y regla, sin imprimir la fila, `id` o valores médicos;
transformar sin ajuste usa `NotFittedError`. Lotes vacíos se rechazan para evitar diferencias
de comportamiento entre consumidores. No se eliminan filas ni se normalizan textos por libre.

### 3. Imputación común y búsqueda de edades sin consultar stroke

La mediana global se obtiene solo de IMC conocidos de entrenamiento. Si no hay ninguno,
el ajuste falla. `bmi_missing` se calcula antes de imputar y existe siempre, incluso si
todos los IMC de train están presentes. Un IMC disponible no se sustituye por su mediana.

Para `age_tree`, usar `DecisionTreeRegressor(criterion="absolute_error", random_state=42,
min_samples_leaf=30)` con solo edad como entrada y el IMC conocido como objetivo auxiliar.
Sus hojas definen intervalos contiguos y sus predicciones son medianas. No usar `stroke`,
`id`, género o trabajo para construir esos grupos. No es un modelo de diagnóstico.

Protocolo interno propuesto, fijo antes de ejecutar:

1. Ordenar las filas conocidas por su orden de entrada. Crear cinco pliegues con
   `KFold(n_splits=5, shuffle=True, random_state=42)` solo entre esos casos.
2. Evaluar la mediana global y árboles con `max_leaf_nodes` 2, 3, 4 y 5. Cada ajuste usa
   únicamente los otros cuatro pliegues; la referencia y el respaldo también se recalculan
   dentro del pliegue. Los IMC ocultados no intervienen en árboles, medianas o selección de cortes.
3. Acumular el error absoluto de cada predicción fuera de pliegue y dividir entre el total
   de IMC conocidos evaluados. Esa es la comparación interna en kg/m²; no promediar pliegues
   con distinto tamaño como si todos tuvieran igual número de pacientes.
4. Elegir menor error; diferencias de hasta `1e-12` kg/m² cuentan como empate numérico,
   resuelto por menos grupos permitidos. Si ningún árbol mejora la mediana más que esa
   tolerancia, conservar la general y registrar «sin mejora interna».
5. Si hay menos de cinco IMC conocidos, omitir la comparación y usar mediana con motivo
   «muestra insuficiente». Con edades constantes o muestras que no permiten dividir,
   los candidatos pueden producir un solo grupo: no inventar intervalos.
6. Reajustar la configuración elegida con todos los IMC conocidos de entrenamiento.
   Cada hoja tendrá al menos 30 conocidos. Sus cortes, medianas y soportes se conservan;
   edades menores/mayores que las observadas caen en el intervalo extremo correspondiente.
   Los cortes del árbol usan `<=` a la izquierda y `>` a la derecha, sin redondearlos al aplicar.

El mínimo 30 es una restricción operativa propuesta para evitar medianas de grupos pequeños;
no procede del límite de publicación del EDA ni garantiza precisión o validez clínica.
Los intervalos finales NO están calculados en #12. Se descubrirán al ejecutar #13 con
entrenamiento verificado. Se podrán comparar ambas estrategias sin cambiar la reserva.

La variante mediana no ejecuta la búsqueda. La variante por edad conserva diagnóstico
agregado: candidatos, MAE fuera de pliegue, configuración elegida y causa de respaldo;
no guarda edades/IMC por paciente, predicciones individuales o pertenencias de pliegues.
El máximo elegido no equivale al número real de grupos. El diagnóstico de implementación
registra `effective_group_count`: número de intervalos utilizados, o 1 para la mediana general.
Si el reajuste final produce una sola hoja, conserva ese ajuste y aclara «reajuste final sin
división», sin cambiar la selección ni las transformaciones para corregir una etiqueta.
No se presenta el error usado para elegir grupos como evaluación independiente.
La comparación de clasificadores en validación y su registro pertenecen al trabajo de
modelado de Carolay; elegir grupos por menor error de IMC no demuestra mayor recall.

Alternativas descartadas ahora: intervalos de cumpleaños elegidos sin evidencia, cortes
manuales guiados por `stroke`, agrupación del dataset completo, KNN y búsqueda ilimitada.
El árbol ofrece intervalos interpretables, ajusta mediana al objetivo de error absoluto
y reutiliza una dependencia ya instalada. No promete el óptimo entre todos los agrupamientos.

### 4. Codificación y escalado con dimensión estable

One-hot significa una columna 0/1 por etiqueta permitida. `OneHotEncoder` recibe categorías
explícitas, `drop=None`, `handle_unknown="error"`, `sparse_output=False` y `dtype=float32`.
Así no se usa el bloque de ceros como sustituto silencioso de un valor ajeno al catálogo.
Un seguimiento de categorías observadas en train permite avisar con `UserWarning` al
transformar etiquetas válidas sin ejemplos, una vez por columna y llamada; no cambia
el catálogo ni el conjunto observado durante transformaciones sucesivas.
La llamada a emitir una advertencia no garantiza que se vea en consola: los filtros de
Python y sus cambios dentro de bibliotecas pueden suprimir o volver a mostrar repeticiones.
Los consumidores que necesiten advertencias por consulta deben capturarlas explícitamente;
el estimador no cambia los filtros globales para forzar visibilidad.

Solo edad, glucosa e IMC se estandarizan: restar la media y dividir por la desviación
poblacional aprendidas en entrenamiento, después de imputar el IMC. Escala 1 si la
desviación es cero. Banderas e indicador de ausencia quedan 0/1.

Salida: matriz densa finita `float32`; orden y 22 columnas definidos por la especificación.
Nombres iniciales `age`, `avg_glucose_level`, `bmi`, `hypertension`, `heart_disease`,
`bmi_missing`; luego `variable__etiqueta`, con variables/categorías en orden del catálogo.
La conversión final a `float32` debe detectar un desbordamiento en lugar de producir infinitos.
El orden de columnas del DataFrame de entrada no altera el orden de salida.

Alternativas: escalado min-max (extremos condicionan el rango), ordinales para categorías
(introduce orden artificial) y eliminar una columna one-hot (referencia menos explícita).
La regresión logística regularizada y la red consumirán la matriz común; cualquier cambio
de representación requiere revisar el contrato, no otro preprocesado en un notebook.

### 5. Reutilización y límites de persistencia

El objeto ajustado conserva estadísticas agregadas, catálogo, categorías observadas,
configuración, diagnóstico de búsqueda y nombres; no filas originales ni IMC ocultados.
Una prueba de ida y vuelta con `pickle` de la biblioteca estándar verifica reutilización
local en la misma versión. Solo se cargarán archivos propios y confiables: un pickle
ajeno puede ejecutar código. No se añade un comando de carga pública ni se sube el artefacto.

El empaquetado con modelo, hashes de datos/reserva/código, entorno y MLflow corresponde
a #27, no se implementa en #13. Se expondrán parámetros/estadísticas para ese consumidor,
sin duplicar su paquete ni garantizar compatibilidad entre versiones de scikit-learn.

## Risks / Trade-offs

- Categoría admitida pero sin ejemplos → se representa y advierte, sin prometer rendimiento;
  el modelo posterior tendrá que documentar esa cobertura.
- Grupos afinados al entrenamiento → cinco pliegues internos, búsqueda pequeña y resultado
  etiquetado como diagnóstico de selección, no prueba independiente de mejora.
- Ausencia de IMC no aleatoria → el experimento ocultando conocidos no reproduce necesariamente
  los ausentes reales. Se mantiene el indicador y la hipótesis, no una conclusión clínica.
- Medianas por edad y flag de ausencia pueden transmitir patrones del dataset → comprobar
  después generalización y limitaciones en modelado, sin usar test para corregirlas.
- Catálogo basado en una fuente con errata → excepción explícita y tests de procedencia;
  cambios futuros del catálogo requieren versión y revisión, no actualización automática.
- Nueva búsqueda añade coste respecto a mediana → solo cuatro árboles por pliegue,
  semilla fija y mínimo 30, sin infraestructura, GPU, servicio externo o dependencias nuevas.
- Los fallos de entrada no deben exponer salud → errores de esquema y regla, sin filas ni logs
  de pacientes. La representación común no constituye validación médica.

## Migration Plan

1. Entregar #12 en su rama y PR propias. No cambiar `src/`, dependencias, CSV o manifiesto.
2. Tras revisión del contrato, implementar #13 en rama propia con tests primero; si se
   adelanta apilada, explicitar que depende del contrato todavía no integrado.
3. Ejecutar regresiones sintéticas locales/CI sin servicios ni pacientes reales. Solo después,
   comprobar opcionalmente ajuste real en train, sin publicar filas o artefactos sensibles.
4. Consumidores adoptan el objeto común al desarrollar sus propias issues; este cambio no
   modifica sus ramas. No reemplazar un modelo existente sin reevaluación autorizada.
5. No hay despliegue actual que revertir. Para abandonar una candidata, conservar sus
   diagnósticos y usar la estrategia `median` en un nuevo experimento identificable;
   no sobrescribir artefactos publicados ni regenerar la reserva.

## Verification

Procedimiento para esta entrega documental, rama `feat/12-preprocessing-contract`, base
`fd53959`. No requiere CSV, modelo, MLflow, credenciales ni datos reservados.

1. `git status --short --branch`: lectura; confirmar la rama y que los cambios son de #12.
2. Con Python 3.12 y herramientas del README, `uv sync --frozen` prepara `.venv/` según el
   lockfile. Puede descargar dependencias y escribe el entorno local; no cambiar el lockfile.
3. `task spec:validate`: debe validar las tres propuestas. Puede usar la red/caché de npx
   para OpenSpec 2.3.0; no entrena, publica o cambia servicios.
4. `npx -y @fission-ai/openspec@2.3.0 validate define-preprocessing-contract --strict --no-interactive`:
   debe validar el cambio sin errores ni avisos. No ejecuta el comportamiento descrito.
5. `task check`: deben pasar las pruebas existentes y controles de formato, shell,
   documentación, secretos y OpenSpec. Crea solo temporales/cachés locales; tests sintéticos.
   Un resultado correcto no significa que `src/preprocess.py` esté implementado.
6. Revisión documental: catálogo y errata trazables; salida 22 columnas; ambas imputaciones;
   grupos aprendidos sin validación/test; límites y responsabilidades de #13/#20/#27 explícitos.
7. Ante un fallo, conservar los archivos y el error concreto. No borrar la reserva, relajar
   requisitos o ejecutar el test real para conseguir un resultado satisfactorio.

Los resultados efectivamente observados se anotan en `PROJECT_LOG.md`. CI de un commit
publicado, revisión humana y comprobación Windows son hechos distintos y no se presuponen.
