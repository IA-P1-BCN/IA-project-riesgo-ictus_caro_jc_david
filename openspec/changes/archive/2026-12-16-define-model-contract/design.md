# Design

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Context

Ver motivación en [proposal.md](proposal.md) y comportamiento en
[la especificación](specs/model-package/spec.md). Base inspeccionada: `fdc0853`, con el
contrato de preprocesado y `src/preprocess.py` ya integrados (#66, #67):
`build_preprocessor(bmi_strategy)` devuelve un estimador clonable con `fit`, `transform`,
`get_feature_names_out()` y 22 columnas `float32`. `docs/preprocesado.md` deja explícitamente
el empaquetado, los hashes y MLflow para #27.

Desde entonces han entrado el baseline (#69), la elección del umbral (#76) y su archivado
(#77), así que `openspec/specs/baseline-training/` ya publica cómo se elige un umbral y que
0.5 sigue siendo el valor por omisión. Este contrato se escribe encima de eso: el paquete
guarda el umbral que aplica **junto a su procedencia**, que distingue el elegido en validación
del 0.5 declarado por omisión. Empaquetar el predeterminado es legítimo mientras el paquete
diga que lo es; lo que no cabe es servirlo como si fuera un umbral ajustado.

Este contrato recoge la propuesta de coordinación de David del 15/12 sobre preprocesado
compartido, entrega conjunta, carga única, respuesta y fallos seguros. Los puntos de su
mensaje que ya eran contrato de #12 no se renegocian aquí. Es propuesta para revisión de
David (quien la consume) y co-revisión de Juan Carlos.

Una mitad sí llega pre-acordada: el 15/12 el equipo decidió que **el umbral elegido vive
dentro del paquete versionado**, y #17 lo dejó anotado en `acuerdos.md` sin marcar la casilla.
Esta propuesta tampoco la marca: la casilla espera a que #27 implemente el paquete, porque
acordar un formato no es tener un artefacto. El formato, en cambio, se decide aquí y no está
pre-acordado.

## Goals / Non-Goals

**Goals:** que la API pueda programarse ya, antes de conocer el modelo final; que el umbral
viaje con el modelo; que una incompatibilidad se detecte al arrancar y no ante un paciente.

**Non-Goals:** elegir el modelo final, fijar el valor del umbral o la X de la regla (#31),
comparar imputaciones de IMC, definir rutas y JSON de la API (#35), tocar la reserva (#14)
o mirar el test (#32).

## Decisions

### 1. Carpeta por versión con tres piezas, y MLflow como registro

`models/<version>/` contiene `config.json` (versión, fecha, tipo, umbral, nombres de columnas,
estrategia de IMC, semilla, versión del manifiesto, versiones de librerías y métricas de
validación), `preprocessor.pkl` y `model.pkl` o `model.keras` según el tipo. `models/` no se
versiona en Git y el paquete se registra además como artefacto de la ejecución de MLflow (#27),
que es la evidencia; los ficheros son lo que consume la API.

Alternativas descartadas: `mlflow.pyfunc` en producción (arrastra MLflow y sus dependencias a
la imagen de despliegue, donde la memoria ya es un riesgo); un único pickle con todo (Keras no
se serializa de forma fiable con pickle); solo `.keras` (no puede contener el baseline).

### 2. El paquete no revela el tipo de modelo a quien lo consume

`config.json` declara `kind`, y la normalización a probabilidad de `stroke=1` **no se
reimplementa aquí**: se delega en la función común que `baseline-training` ya publica
(`positive_probabilities` en `src/baseline.py`), la misma que extrajo #76 a petición de David
precisamente porque llamar a `predict_proba` a ciegas rompía con Keras. Dos implementaciones de
esa normalización permitirían que la probabilidad servida por la API no fuera la misma con la
que se midieron las métricas que justificaron el umbral: se elegiría el punto de corte por un
camino y se aplicaría por otro.
Así #36 se implementa antes de cerrar #24, y si TensorFlow no cabe en la memoria del plan
gratuito se puede desplegar el baseline sin reescribir la API. La red es la entrega del
nivel esencial; esto no la sustituye, solo evita que el despliegue dependa de esa incógnita.

### 3. Interfaz mínima en `src/model_package.py`

`load_package(ruta)` restaura y comprueba el paquete; `predict(paquete, X)` devuelve por fila
clase, probabilidad y advertencias. La ruta llega por variable de entorno (`MODEL_PACKAGE_DIR`
en `.env.example`), nunca por la petición, y no se busca «el último modelo»: un pickle ejecuta
código al restaurarse, como ya advierte `docs/preprocesado.md`, y elegir solo se hace al
entrenar. Lógica en Python con tests (regla 7); la API importa esta función, no reimplementa
la transformación.

Las advertencias del preprocesado son `UserWarning` emitidos en `transform`, así que
`predict` las captura con `warnings.catch_warnings(record=True)` y `simplefilter("always")`,
y las devuelve como texto. Su mensaje ya nombra solo la columna, sin el valor recibido.

### 3bis. Forma del resultado, y quién construye las 22 columnas

`predict(paquete, X)` recibe `X` como tabla de filas con los diez predictores y devuelve una
respuesta por fila, en el mismo orden y en la misma cantidad, sin claves para emparejar: la
posición es el contrato. Si el modelo devolviese un número de probabilidades distinto del de
filas, se responde con error en lugar de emparejar por posición algo que podría estar
desplazado.

El reparto que esto implica, y que conviene confirmar antes de implementar: **la API entrega
los diez campos del dataset y nunca las 22 columnas**; la función común las produce con el
preprocesado del paquete y se las pasa al modelo. Así el esquema HTTP de #35 no queda atado al
preprocesado, y un cambio de catálogo no obliga a tocar la API.

La firma, con tipos, y la estructura que devuelve, para que #36 sepa dónde leer cada cosa:

```python
def load_package(ruta: Path) -> ModelPackage: ...
def predict(paquete: ModelPackage, X: pd.DataFrame) -> dict: ...
```

```python
{
    "version": "2026-12-17-logreg",  # qué versión respondió
    "model_kind": "sklearn",  # informativo; no cambia cómo se consulta
    "threshold": 0.42687,  # el aplicado, no el enviado
    "threshold_provenance": {"group": "validation", "rule": "máximo recall con precisión >= 0.13"},
    "warnings": ["gender: categorías permitidas no observadas en entrenamiento"],
    "predictions": [  # una por fila, en el orden de X
        {"row": 0, "class": 1, "probability": 0.5123, "warnings": []},
        {
            "row": 1,
            "class": 0,
            "probability": 0.0412,
            "warnings": ["IMC estimado con la mediana de entrenamiento"],
        },
    ],
}
```

`warnings` de arriba son los del lote —los que `transform` emite por columna y por llamada— y
los de cada predicción son los del paciente. `version` y `threshold` viajan una sola vez por
consulta, no repetidos en cada fila. Nada de esto fija el JSON HTTP de #35: es el contrato entre
módulos, y #35 decide qué parte expone y con qué nombres.

Sobre los avisos, hay dos clases y no se pueden tratar igual. Los que emite `transform` son por
columna y por llamada, así que acompañan a la respuesta del lote; no pueden atribuirse a un
paciente concreto. El aviso de IMC estimado, en cambio, sí es por paciente, y **no lo emite el
preprocesado**: lo deriva la función común de la columna que marca la ausencia.

### 4. El umbral vive en la configuración, no en la petición

Clase positiva con `probabilidad >= umbral`. El valor del baseline ya se eligió con
validación en #17, con la regla «máximo recall con precisión ≥ X» acordada por el equipo el
15/12, y su valor definitivo lo fija #31; se registra en MLflow (`threshold` es una de las
métricas fijas de `ml-rules.md`). Aquí solo se fija dónde vive y que es inmutable: un formulario
que deje moverlo convierte cada consulta en otra decisión clínica sin registro. La respuesta
informa del umbral aplicado para que una captura de pantalla sea reproducible.

### 5. El umbral se comprueba al cargar, no al primer paciente

Si el umbral es lo que este contrato pone dentro del paquete, es también lo que hay que
verificar al sacarlo. Sin esta comprobación, un paquete con el umbral ausente, fuera de rango
o con el 0.5 sin ajustar cargaría sin protestar y la API serviría pacientes con un punto de
corte distinto del acordado. Por eso la carga exige además **la procedencia**: el grupo y la
regla con que se eligió, o bien que se declaró por omisión. Un umbral sin criterio no se puede
auditar, y `baseline-training` admite tanto el 0.5 declarado como uno elegido: solo la
procedencia los distingue, así que lo que se rechaza no es el 0.5, es el silencio.

Y por eso un umbral inválido **no se sustituye** por el predeterminado del entrenamiento:
responder con 0.5 cuando se esperaba uno ajustado no es un respaldo, es otra decisión clínica
sin que nadie la haya tomado.

### 6. La compatibilidad se comprueba con nombres, no con el número de columnas

Al cargar se comparan los nombres de `config.json` con `get_feature_names_out()` del
preprocesado restaurado, y su número con el que el modelo declara esperar; además se comparan
las versiones de scikit-learn, NumPy y, si procede, TensorFlow.

Del modelo **solo** se puede comprobar la cantidad, y conviene decirlo en vez de prometer más:
el preprocesado entrega una matriz sin nombres, así que el clasificador de scikit-learn expone
`n_features_in_ = 22` pero no `feature_names_in_`. Por eso la autoridad del esquema es
`config.json`, verificada contra el preprocesado; el modelo solo confirma que el ancho encaja.

Cómo se lee ese ancho **depende de la librería y esa diferencia vive dentro del cargador**, no
en quien consulta: scikit-learn lo expone en `n_features_in_`, que un modelo de Keras no tiene;
allí el ancho se lee de la forma de entrada (`input_shape[-1]`, comprobado en Keras 3.16 sobre
un modelo ajustado). Despachar por `kind` en ese punto es lo que permite que el resto del
contrato siga sin saber de qué tipo es el modelo.

La estrategia de IMC se contrasta con `bmi_strategy_`, el estado que dejó el ajuste, no con el
parámetro `bmi_strategy`: ese parámetro puede cambiarse después de ajustar sin que el ajuste
cambie, de modo que compararlo daría por bueno un paquete que imputa de otra forma.

Dos catálogos distintos pueden
dar 22 columnas igualmente, y pickle no garantiza compatibilidad entre versiones: por eso el
fallo es en la carga.

El paquete serializa `PatientPreprocessor`, una clase de `src/preprocess.py`: al restaurarla se
recuperan sus datos pero se ejecuta el **código actual**. Un cambio en esa clase que conserve
los nombres de columnas no lo detecta ninguna de las comprobaciones anteriores, así que la
configuración registra también el commit que escribió el paquete. Ese contraste es deliberado:
las librerías, que cambian cada meses, se exigen iguales; el código propio, que cambia a
diario, solo se avisa. Exigirlo igual dejaría ilegible cada paquete al commit siguiente. Queda
dicho que la garantía es más débil ahí, en vez de dar por cubierto lo que no lo está.

Del manifiesto de partición se registra su **identidad**: el hash del CSV, el **hash de sus
índices** y su configuración. No basta con `schema_version`, que identifica el formato del
fichero, ni con el hash del CSV más la configuración: la validación del manifiesto comprueba
tamaños, rango, estratificación y que cada fila se use una vez, pero no que los índices deriven
de la semilla, así que dos repartos distintos del mismo CSV con la misma configuración son
ambos válidos. Solo el hash de los índices distingue qué pacientes entrenaron.

### 7. Las versiones se comparan exactas, y el remedio es regenerar

«Coinciden» se interpreta como igualdad exacta, incluido el último número. Es la opción cara:
cualquier `uv lock` deja ilegibles los paquetes anteriores. Se elige igual porque restaurar un
objeto serializado bajo otra versión de scikit-learn o Keras puede cambiar predicciones en
silencio, y aquí el fallo ruidoso es preferible. El coste es asumible en este proyecto: el
baseline se reentrena en segundos y #27 reescribe el paquete, así que el remedio es regenerar,
no relajar la comprobación. Si el equipo prefiere avisar en lugar de fallar, es una decisión
suya y cambia este párrafo y su escenario.

## Risks / Trade-offs

- **TensorFlow en el plan gratuito**: el acuerdo de despliegue vencía el 14/12 y sigue sin
  marcar. El paquete agnóstico limita el daño, pero la comprobación de memoria sigue siendo
  necesaria antes de prometer una red desplegada; la decisión se anota en el README.
- **Pickle entre versiones**: mitigado registrando versiones y comprobándolas, con el lockfile
  fijando el entorno; no se promete compatibilidad hacia atrás ni se cargan artefactos ajenos.
- **Umbral elegido con pocos positivos**: validación con ~5 % de positivos da umbrales
  inestables. Se registra la ejecución que lo fijó y no se retoca mirando el test.
- **Una sola carga al arrancar**: cambiar de versión exige reiniciar el servicio. Es el
  comportamiento buscado; recargar en caliente mezclaría versiones en una misma sesión.
- **Advertencias en la respuesta**: informan de cobertura, no de riesgo clínico. El texto no
  debe presentarse al paciente como diagnóstico.

## Migration Plan

1. Entregar #20 como contrato en su rama y PR propias, sin tocar `src/`.
2. Implementar en #27 el escritor del paquete y la función común, con tests sintéticos;
   David puede programar #36 contra la firma con un paquete de prueba generado por esos tests.
3. Marcar el acuerdo «Artefacto del modelo» en `docs/agents/acuerdos.md` **en la PR de #27**,
   no en la de esta propuesta: acordar un formato no es tener un artefacto.
4. Al elegir el modelo final (#24) se escribe una versión nueva; la API no cambia.
5. Para revertir, se vuelve a apuntar `MODEL_PACKAGE_DIR` a la versión anterior; no se
   sobrescriben paquetes publicados.

## Verification

1. `task spec:validate` y `npx -y @fission-ai/openspec@2.3.0 validate define-model-contract
   --strict --no-interactive`: sin errores ni avisos.
2. `task check`: puerta de calidad completa, incluidos docs y secretos.
3. Revisión documental: que el contrato no fije el valor del umbral, no invada el esquema de
   la API y no dé por implementado #27.

Lo observado se anota en `PROJECT_LOG.md`. CI del commit publicado y revisión humana son
hechos distintos y no se presuponen.
