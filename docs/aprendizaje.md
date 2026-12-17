# El proyecto paso a paso: un ciclo de desarrollo con datos

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

Guía para quien llega sin saber de *machine learning*. Cuenta qué hicimos, en qué orden, qué
decidimos y qué aprendimos, con las cifras reales del proyecto. Los detalles técnicos están en
las guías enlazadas; aquí solo lo necesario para entender el porqué.

## La idea en una frase

En el software de siempre, **el código decide**: si escribes `si edad > 60 entonces riesgo`,
el programa hace exactamente eso. En *machine learning*, **los datos deciden**: le damos al
programa miles de pacientes con su resultado y él aprende la regla. Por eso el ciclo de vida
(SDLC) cambia: aparecen fases para los datos y una forma especial de probar el resultado.

| Fase del SDLC clásico | Fase con datos (este proyecto) | Hito |
|---|---|---|
| Planificación | Organizar equipo, repo, tablero y reglas | H1 |
| Requisitos | Entender el problema y elegir qué medir | H1 |
| Análisis | Conseguir los datos y explorarlos (EDA) | H1 |
| Diseño | Separar los datos en tres grupos y prepararlos | H1 |
| Implementación | Modelo sencillo (baseline) y red neuronal | H1, H2 |
| Pruebas | Experimentos medidos, regla de selección y test final | H3 |
| Despliegue | API que recibe un paciente y responde | H4 |
| Mantenimiento | Informe, demo y lo que haría falta vigilar | H5 |

Es la misma idea que el modelo **CRISP-DM**, el ciclo estándar de los proyectos de datos.

---

## 1. Planificación: organizarse antes de tocar datos

**Qué hicimos.** Un repositorio en GitHub con: issues (tareas) agrupadas en 5 hitos, un tablero,
ramas por tarea, *pull requests* revisadas por otra persona y una puerta de calidad
(`task check`) que pasa los tests, el linter y un detector de secretos. El CI la repite en
GitHub en cada PR.

**Decisiones.**
- `main` protegida: nadie sube directamente; todo pasa por PR y revisión.
- Los cambios de comportamiento se escriben antes como propuesta (OpenSpec) y, al terminar,
  se archivan como especificación. Así la spec explica qué hace el sistema sin leer el código.
- Debe funcionar igual en Windows, macOS y Linux (el equipo usa los tres).

**Aprendizaje.** En ML el resultado depende de muchos pasos pequeños; sin orden, nadie sabe qué
modelo salió de qué datos. La organización no es burocracia: es lo que permite reproducir.

## 2. Requisitos: qué problema resolvemos y cómo sabremos si está bien

**El problema.** Dados los datos de salud de un paciente (edad, hipertensión, glucosa, IMC…),
predecir si ha tenido un ictus. Es **clasificación binaria**: sí o no.

**La trampa.** Solo **un 5 %** de los pacientes tuvo ictus. Un modelo que diga siempre «no»
acierta el 95 % y no sirve para nada. Por eso la **exactitud** (*accuracy*) no vale aquí.

**Decisión: medir el recall.** *Recall* = de los pacientes que **sí** tuvieron ictus, cuántos
detecta el modelo. No detectar un ictus cuesta más que una falsa alarma. Pero un modelo que
diga siempre «sí» tiene recall 100 %, así que se acompaña de la **precisión** = de los que el
modelo marca, cuántos lo son de verdad. Se registran siempre las mismas cinco medidas: recall,
precisión, F1 (equilibrio de las dos), AUC (lo bien que ordena de más a menos riesgo) y umbral.

**Aprendizaje.** Elegir la métrica es un requisito de negocio, no un detalle técnico: cambia
qué modelo gana.

## 3. Análisis: conseguir y explorar los datos

**Datos.** 5110 pacientes de un dataset público de Kaggle. Su licencia no permite
redistribuirlo, así que **no está en Git**: `task data:fetch` lo descarga y comprueba su huella
(sha256) para que todos usemos exactamente el mismo archivo.

**EDA (análisis exploratorio).** Antes de modelar, mirar. Algunas cosas que vimos en train:
- Con hipertensión, el 12,6 % tuvo ictus; sin ella, el 4,0 %. Con cardiopatía, 16,1 % frente a 4,2 %.
- Falta el IMC en el **20 %** de los pacientes con ictus, pero solo en el 3,7 % del resto.
  El hueco no es aleatorio: **que falte el dato ya es información**.

**Decisión.** Guardar un indicador «faltaba el IMC» además de rellenarlo (ver fase 4).

**Aprendizaje.** El EDA no es decorativo: de él salen decisiones de preparación. Y se hace
**solo con train**, por lo que se explica en la fase siguiente. Guía: [EDA](eda.md).

## 4. Diseño: tres grupos de datos y una preparación sin trampas

**La analogía del examen.** Si estudias con las mismas preguntas del examen, sacarás buena nota
sin haber aprendido. Para no engañarnos, dividimos los pacientes **una sola vez** y con semilla
fija (42), conservando el 5 % de positivos en cada grupo:

| Grupo | Pacientes | Con ictus | Analogía | Para qué |
|---|---|---|---|---|
| train (60 %) | 3066 | 149 | apuntes | el modelo aprende |
| validación (20 %) | 1022 | 50 | simulacros | comparamos modelos y elegimos umbral |
| test (20 %) | 1022 | 50 | examen final | se mira **una sola vez**, al final |

**Preparación (preprocesado).** El modelo solo entiende números:
- **Imputar**: rellenar el IMC que falta con la mediana de train (28,1) y añadir el indicador.
  Probamos también una mediana por grupos de edad: el resultado fue prácticamente igual, así
  que nos quedamos con la opción sencilla.
- **One-hot**: convertir categorías («Private», «Self-employed»…) en columnas de 0 y 1.
- **Estandarizar** edad, glucosa e IMC, para que ninguna pese más solo por su escala.

**La regla de oro: sin fugas de datos (*data leakage*).** La mediana y las escalas se calculan
**solo con train** y se aplican tal cual a los demás grupos. Si usáramos validación o test para
calcularlas, el modelo «vería» un poco del examen. El mismo preprocesador viaja con el modelo
hasta la API, para tratar igual a un paciente nuevo.

**Aprendizaje.** Las fugas de datos son el error más común en ML: dan resultados brillantes que
luego no se repiten. Guías: [partición](particion.md) · [preprocesado](preprocesado.md).

## 5. Implementación (1): primero un modelo sencillo

**Qué hicimos.** Una **regresión logística** como *baseline* (punto de referencia). Para el
desbalance usamos `class_weight`: cada paciente con ictus pesa unas 20 veces más al aprender,
para que el modelo no ignore la clase rara.

**El umbral.** El modelo no dice «sí» o «no»: da una **probabilidad**. El umbral decide a partir
de qué probabilidad decimos «sí». Con el umbral por defecto (0,5) detectaba 39 de 50 en
validación. El equipo fijó una **regla**: *el umbral con máximo recall cuya precisión llegue a
0,13; si empatan, el de más precisión*. Con ella detecta **44 de 50**. Descartamos maximizar F1:
subía la precisión pero detectaba solo 16 de 50.

**Aprendizaje.** Sin baseline no sabes si un modelo complejo aporta algo. Y el umbral es una
decisión tan importante como el modelo. Guía: [baseline](baseline.md).

## 6. Implementación (2): la red neuronal

**Qué hicimos.** Una red densa con Keras: capas de neuronas que combinan las variables.
Como tiene muchos parámetros y pocos positivos, se **sobreajusta** con facilidad (memoriza
train en lugar de aprender). Para evitarlo:
- **Dropout**: en cada paso apaga neuronas al azar, para que no dependa de ninguna en concreto.
- **L2**: penaliza los pesos grandes.
- **Early stopping**: para de entrenar cuando la validación deja de mejorar y se queda con la
  mejor época.

**Resultado en validación.** 45 de 50 con algo más de precisión que el baseline, y un AUC
parecido (0,838 frente a 0,842): ordena igual de bien, no mucho mejor.

**Aprendizaje.** Más complejo no significa mucho mejor con datos tabulares pequeños. La red
aporta poco sobre la logística; lo importante es controlar el sobreajuste. Guía: [red](red.md).

## 7. Pruebas (1): experimentos trazables

**MLflow.** Cada entrenamiento se registra con sus parámetros, las cinco métricas y el modelo
empaquetado (preprocesador + modelo + umbral). Hicimos **43 ejecuciones**, exportadas a
`reports/experimentos.csv` para compartirlas.

**Experimentos.**
- **Hiperparámetros con Optuna**: 30 pruebas automáticas de tamaño de la red, dropout, L2 y
  velocidad de aprendizaje. Ninguna supera 45 de 50; la mejor lo consigue con menos falsas alarmas.
- **Desbalance**: pesar las clases (`class_weight`) frente a **sobremuestrear** (repetir
  pacientes con ictus). En la logística empatan; en la red el sobremuestreo quedó peor (39 de 50),
  aunque esa comparación no fue del todo limpia. Se mantiene `class_weight`, que es más simple.
- **Validación cruzada** dentro de train: entrenar cinco veces con trozos distintos para ver
  cuánto varían las métricas por azar. Varían mucho: el recall del baseline fue de 0,73 a 0,90
  según la ronda, con el mismo modelo. Con pocos positivos, unos pocos pacientes lo mueven todo.

**Selección.** La misma regla del umbral elige el modelo: **`red-optuna`** (32 neuronas,
dropout 0,5), 45 de 50 en validación con precisión 0,152. La regla se escribió en el README
**antes** de mirar el test, para no poder ajustarla al resultado.

**Aprendizaje.** Un experimento que no se registra no existió. Y la regla de decisión se fija
antes de ver el resultado, como en un ensayo clínico. Guía: [experimentos](experimentos.md).

## 8. Pruebas (2): el examen final, una sola vez

**Qué hicimos.** El 17/12 evaluamos `red-optuna` en test, **una única vez**, sin cambiar nada.
Una herramienta guarda un recibo para impedir repetirla en la misma máquina.

| Grupo | Recall | Precisión | AUC |
|---|---|---|---|
| train | 0,866 | 0,148 | 0,879 |
| validación | 0,900 | 0,152 | 0,845 |
| **test** | **0,760** (38 de 50) | **0,138** | **0,833** |

En test: 38 ictus detectados, 12 no detectados, 238 falsas alarmas y 734 sanos bien clasificados.

**Cómo leerlo.**
- La precisión sigue por encima de 0,13: la regla se cumple.
- El recall baja de 0,90 a 0,76. ¿Por qué? Elegimos el mejor de más de 40 intentos midiendo
  siempre con los mismos 50 positivos de validación: algo de esa ventaja era suerte. Es el
  **sobreajuste a la validación**. Con 50 positivos, el intervalo de confianza del 95 % para
  38/50 va de 0,63 a 0,86: hay mucha incertidumbre.
- El AUC casi no cambia: el modelo ordena igual de bien; lo que cambia es cuántos casos quedan
  por encima del umbral fijado en validación.
- **No se reajusta nada.** Si cambiáramos el modelo mirando el test, el test dejaría de ser un
  examen y no tendríamos ninguna estimación honesta.

**Aprendizaje.** El test es la única cifra creíble de cara a pacientes nuevos, y suele ser peor
que la de validación. Reportarla tal cual es parte del trabajo. Detalle:
[evaluación final](evaluacion-final.md#resultado-de-la-evaluación-real).

## 9. Despliegue: del notebook a un servicio (en curso)

**Plan (H4).** Una API con FastAPI: `/health` para saber si está viva y `/predict` para recibir
un paciente y devolver clase, probabilidad y avisos. Usa el paquete versionado del modelo, así
que aplica el mismo preprocesado y el mismo umbral. Después: Docker, guardar entradas y
predicciones (solo datos inventados) en SQLite y publicarla.

**Aprendizaje.** Un modelo solo aporta valor cuando alguien puede usarlo. Empaquetar juntos
preprocesador, modelo y umbral evita la causa más típica de fallos al desplegar: preparar los
datos distinto que al entrenar.

## 10. Mantenimiento: informe, demo y qué vigilar

**Plan (H5).** Informe con métricas de test, matriz de confusión, diferencia train-test y
variables que más pesan; README final; demo y ensayo.

**Qué haría falta en un proyecto real.**
- **Vigilar la deriva**: si cambian los pacientes, el modelo envejece y hay que volver a medir.
- **MLflow compartido** (no uno local por persona): compartir experimentos nos costó tiempo.
- **Más datos positivos**: con 50 casos por grupo, cualquier cifra es incierta.

---

## Lo transversal: lo que se hace en todas las fases

| Práctica | Qué es | Por qué |
|---|---|---|
| Tests automáticos | más de 480 pruebas en `task check` | un cambio no rompe lo anterior |
| CI | GitHub repite `task check` en cada PR | lo que funciona en tu máquina funciona en otras |
| Revisión por pares | otra persona aprueba cada PR | se detectan errores y todos conocen el código |
| Semillas fijas | mismo azar en cada ejecución | resultados reproducibles |
| Seguridad | sin secretos ni datos de pacientes en Git | protección de datos y licencia del dataset |

## Glosario mínimo

| Término | Significado |
|---|---|
| Recall (sensibilidad) | de los que tienen ictus, cuántos detecta |
| Precisión | de los que marca, cuántos tienen ictus |
| F1 | media que equilibra recall y precisión |
| AUC-ROC | lo bien que ordena de más a menos riesgo (0,5 = azar, 1 = perfecto) |
| Umbral | probabilidad a partir de la cual se dice «sí» |
| Sobreajuste | aprender de memoria los datos y fallar con nuevos |
| Fuga de datos | usar información de validación o test al entrenar |
| Imputar | rellenar un dato que falta |
| Hiperparámetro | ajuste que se fija antes de entrenar (dropout, L2, tamaño) |
| Desbalance | una clase mucho más rara que la otra (aquí, 5 %) |

## Las cinco lecciones

1. **La métrica es un requisito**: con un 5 % de positivos, la exactitud engaña; manda el recall.
2. **Separar los datos y no hacer trampas**: todo se ajusta con train; el test, una vez.
3. **Empezar simple**: la logística casi iguala a la red.
4. **Registrar todo y decidir con reglas fijadas antes**: MLflow y la regla de selección.
5. **La validación es optimista**: el test real (0,76) es la cifra honesta, y se reporta tal cual.
