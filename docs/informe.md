# Informe de rendimiento: evaluación del modelo final (#45)

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Evaluación original: Juan Carlos (`jcxk`); selección del modelo y umbral: trabajo del equipo
documentado en [experimentos](experimentos.md). Este informe interpreta evidencia publicada;
no ejecuta otra evaluación ni acredita utilidad clínica.

## Alcance y procedencia

El prototipo clasifica **antecedentes de ictus**, no el riesgo de sufrir uno en el futuro.
El modelo final es `red-optuna`, paquete `2026-12-16-red-optuna-4c5e184c`. Se eligieron modelo
y umbral con validación antes de consultar el test. El umbral declarado del paquete es 0,5137;
se conserva sin reajustes después de observar los resultados.

**Fuente de los resultados:** [evaluación final publicada](evaluacion-final.md#resultado-de-la-evaluación-real),
incorporada en `main` antes de `03da46e`. Las tablas siguientes transcriben sus agregados,
redondeados a tres decimales; no son cálculos nuevos sobre pacientes. La evaluación original
se hizo una sola vez el 17/12/2026, con el evaluador `6f4e384` y la ejecución MLflow
`439ca6e1e35b4d6491bcabc333fb7659`. El recibo y los agregados completos están en el equipo
de Juan Carlos. No hacen falta el CSV ni acceso a su MLflow para leer o verificar esta transcripción.

La identidad del paquete se conserva en [la ficha de selección](../reports/final_selection.json).
Las tablas originales son la fuente del resultado experimental; este documento es su lectura
para la entrega. Si aparece una discrepancia, contrastar esa fuente y el recibo original:
no repetir el test ni cambiar números para hacerlos coincidir.

## Métricas por partición

Entrenamiento (`train`) contiene los datos usados para ajustar el modelo. Validación se usó
para elegirlo y fijar su umbral. Test es el conjunto reservado para la evaluación final.
La categoría positiva, `stroke=1`, significa **con antecedentes de ictus** en este dataset.

| Grupo | Pacientes (positivos) | Recall | Precisión | F1 | AUC-ROC |
|---|---|---|---|---|---|
| train | 3066 (149) | 0,866 | 0,148 | 0,253 | 0,879 |
| validación (#31) | 1022 (50) | 0,900 | 0,152 | 0,260 | 0,845 |
| **test** | 1022 (50) | **0,760** | **0,138** | **0,233** | **0,833** |
| diferencia train − test | | 0,106 ⚠ | 0,010 | 0,020 | 0,046 |

- **Recall:** proporción de personas realmente positivas que el modelo clasifica como positivas.
  En test detecta 38 de las 50 personas con antecedentes: 76 %.
- **Precisión:** proporción de personas predichas como positivas que realmente son positivas.
  En test son 38 de 276: aproximadamente 13,8 %. No significa que el modelo acierte el 13,8 %
  de todos los pacientes ni que esa sea la probabilidad individual de un ictus futuro.
- **F1:** combina recall y precisión; aquí es 0,233 en una escala de 0 a 1, no un porcentaje
  de pacientes acertados.
- **AUC-ROC:** resume cómo ordena el modelo a positivos y negativos al variar el umbral.
  El 0,833 de test no es un 83,3 % de exactitud ni demuestra probabilidades bien calibradas.

## Matriz de confusión del test

Son **recuentos de pacientes** de los 1.022 del test, con el modelo y umbral anteriores.
Las filas son la categoría real; las columnas, la categoría predicha. Categoría 0: sin
antecedentes de ictus registrados. Categoría 1: con antecedentes de ictus registrados.

| | predicho 0 | predicho 1 |
|---|---|---|
| **real 0** | 734 | 238 |
| **real 1** | 12 | 38 |

Lectura: 734 personas sin antecedentes se clasifican correctamente como negativas; 238 sin
antecedentes se clasifican como positivas; 12 con antecedentes no se detectan; 38 con
antecedentes se clasifican correctamente como positivas. «Sin antecedentes» no equivale
a estar sano en todos los aspectos.

Por tanto, el modelo marca 276 personas como positivas y 238 de ellas no tienen el antecedente
registrado. Esto ilustra la carga de falsas alarmas **en este test**. No estima directamente
la carga de trabajo de un hospital con otra población, prevalencia o procedimiento asistencial.

## Diferencia entre entrenamiento y test

La comparación usa el mismo paquete y umbral. La dirección es siempre **entrenamiento menos
test**, no validación menos test. La regla acordada activa una alarma cuando la diferencia
absoluta de una métrica supera 0,05. Para recall y precisión son cinco puntos porcentuales;
para F1 y AUC son 0,05 unidades de su escala de 0 a 1, no un porcentaje de pacientes acertados.

El recall pasa de 0,866 en entrenamiento a 0,760 en test: aproximadamente **10,6 puntos
porcentuales menos**, por encima del límite de alarma. Las diferencias de precisión (0,010),
F1 (0,020) y AUC (0,046) no superan ese límite. La alarma original se calculó con los valores
completos, no restando los valores redondeados de esta tabla.

El descenso del recall es compatible con optimismo del ajuste o de la selección, pero por
sí solo no identifica una causa. Validación se reutilizó en numerosos experimentos y solo
hay 50 positivos en test: una persona positiva cambia el recall en dos puntos porcentuales.
La fuente publica un intervalo de Wilson al 95 % de aproximadamente 0,63–0,86 para el recall
de test; expresa incertidumbre muestral, no una garantía de rendimiento en otro hospital.

La precisión de test queda numéricamente por encima del mínimo 0,13 usado **en validación**
para seleccionar el modelo. Esto no convierte el test en otra fase de selección ni ese mínimo
educativo en un requisito clínico validado. No se reajusta el umbral ni se elige otro modelo
después de conocer el test.

## Importancia de los predictores en validación (#46)

El [JSON agregado](../reports/importance_validation.json) es la fuente de esta ejecución;
el [procedimiento](importancia.md) describe cómo reproducirla. Se usó el mismo paquete final
sobre **1.022 pacientes de validación, 50 positivos**, sin volver a evaluar el test.
El AUC original fue 0,845391. Cada predictor original se mezcló cinco veces, con semilla 42;
la importancia es AUC original menos AUC tras mezclar. Las barras expresan media y desviación
entre permutaciones, en unidades de AUC; no porcentajes ni intervalos de confianza clínicos.

![Pérdida de AUC al permutar cada predictor en validación](../reports/figures/importance_validation.svg)

Tres conclusiones de esta ejecución:

1. **La edad es el predictor del que más depende la ordenación del modelo en esta validación.**
   Su pérdida media de AUC es 0,2436, con desviación 0,0129, mucho mayor que la de las demás
   variables. Esto describe el paquete y la muestra analizados, no demuestra que la edad
   cause un ictus ni cuantifica el efecto de cambiar la edad de una persona.
2. **Hipertensión e IMC tienen pérdidas medias parecidas y bastante menores:** ambas rondan
   0,0119; sus desviaciones son 0,0037 y 0,0073, respectivamente. La diferencia entre esas
   dos medias es muy pequeña; con cinco permutaciones no se presenta una jerarquía firme entre
   ellas. Son medidas de uso predictivo, no una comparación de gravedad clínica.
3. **Las demás medias son pequeñas, y dos son negativas.** Glucosa media y género dan
   aproximadamente -0,0036 y -0,0015 unidades de AUC; no se recortan a cero ni se interpretan
   como factores protectores. La variación, los predictores correlacionados y las combinaciones
   poco realistas creadas al mezclar limitan la lectura: una importancia pequeña no demuestra
   irrelevancia clínica. Además, validación ya se utilizó para seleccionar el modelo, así que
   este gráfico es exploratorio y no otra evaluación independiente.

## Conclusión y límites

El prototipo detecta una parte importante de los antecedentes positivos del test, pero omite
12 de 50 y produce muchas falsas alarmas. Es evidencia de un ejercicio reproducible de
clasificación; **no basta para recomendar uso asistencial ni decisiones automáticas sobre
pacientes**. Una evaluación externa, calibración y revisión clínica serían trabajos distintos,
no capacidades demostradas por esta entrega. El análisis de importancia anterior tampoco
convierte las asociaciones aprendidas en relaciones causales.

## Cómo verificar esta entrega

1. Abrir la revisión de `docs/45-performance-report` que se vaya a revisar y este documento.
   No se necesitan datos de pacientes, credenciales ni servicios. La revisión inicial parte
   de `main` `03da46e`; usar el commit de su PR cuando exista.
2. Abrir el enlace de evaluación final y comparar ambas tablas: deben coincidir exactamente.
   Comprobar las sumas de la matriz: 1.022 pacientes, 50 positivos reales, 276 positivos
   predichos y 38 positivos correctamente detectados. Es aritmética de agregados publicados,
   no una nueva evaluación. Si difieren, detener la revisión e investigar la transcripción.
3. Confirmar que la explicación distingue categoría real/predicha, entrenamiento/validación/test
   y puntos porcentuales/unidades de AUC. No debe afirmar diagnóstico o causalidad.
4. Ejecutar `task docs:check` y `git diff --check`: solo leen archivos; se esperan enlaces,
   presupuesto documental y formato correctos. Si fallan, corregir el documento, no los datos.
5. No ejecutar `task model:evaluate-final`, entrenamiento ni comandos de publicación para
   comprobar este informe. La revisión de contenido corresponde a Juan Carlos; no se supone
   realizada por el mero hecho de pasar las comprobaciones documentales.
