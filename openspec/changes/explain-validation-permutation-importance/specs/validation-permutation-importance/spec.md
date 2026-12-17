# Spec Delta

## Purpose

Explicar qué predictores utiliza un paquete ajustado sobre su validación, con resultados
reproducibles, sin modificar el modelo ni volver a evaluar el test reservado.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## ADDED Requirements

### Requirement: Análisis exclusivo de validación verificada

El análisis SHALL usar solo las filas de validación del manifiesto compartido y SHALL comprobar
la identidad del CSV y de la partición contra el paquete. SHALL NOT recalcular particiones,
muestrear el test ni obtener predicciones o métricas sobre entrenamiento o test.

#### Scenario: Recursos compatibles
- **WHEN** CSV, manifiesto y paquete representan la misma partición y validación tiene ambas clases
- **THEN** solo validación llega al cálculo de importancia

#### Scenario: Identidad discrepante o lectura inestable
- **WHEN** el CSV o la partición no coinciden, o los bytes usados para construir la tabla no son los verificados
- **THEN** se rechaza el análisis antes de inferencia y no se publican resultados

### Requirement: Diez predictores originales sin aprendizaje

El análisis SHALL permutar cada uno de los diez predictores originales por separado antes
del preprocesado ajustado y conservar intacto el resto del lote. SHALL consultar el paquete
mediante su inferencia compartida, sin ajustar preprocesado, modelo o umbral. SHALL excluir
identificadores y categoría real de las entradas predictivas.

#### Scenario: Columna categórica o IMC ausente
- **WHEN** se permuta una categoría o el IMC con sus nulos
- **THEN** se mueve el predictor original completo, y el paquete genera sus columnas internas

#### Scenario: Lote después del cálculo
- **WHEN** terminan las permutaciones
- **THEN** los datos originales, el paquete y el manifiesto siguen sin cambios

### Requirement: Importancia definida como pérdida de AUC

La importancia SHALL ser AUC de validación original menos AUC tras permutar, con cinco
repeticiones por predictor y semilla 42. SHALL conservar las diferencias sin redondear para
resumirlas por media y desviación estándar poblacional entre permutaciones. SHALL rechazar
un resultado no finito y conservar importancias nulas o negativas.

#### Scenario: Permutar empeora la ordenación
- **WHEN** la media de AUC permutada queda por debajo de la original
- **THEN** la importancia media es positiva y se expresa en unidades de AUC

#### Scenario: Permutar mejora o no cambia la ordenación
- **WHEN** las diferencias son negativas o cero
- **THEN** se publican con ese signo, sin recortarlas ni interpretarlas como protección causal

### Requirement: Ejecución reproducible y compatible con el paquete

Con los mismos datos, paquete, configuración y entorno compatible, el análisis SHALL conservar
el orden de predictores y las permutaciones reproducibles. SHALL cargar un paquete propio
confiable una vez por ejecución y respetar sus comprobaciones de versiones y esquema.
SHALL NOT sustituir un paquete que falle ni buscar otro automáticamente.

#### Scenario: Repetición controlada
- **WHEN** se repite el cálculo con las mismas entradas y dependencias
- **THEN** se reproducen los agregados dentro de la tolerancia numérica documentada

#### Scenario: Paquete incompatible
- **WHEN** falta el paquete o no supera su carga
- **THEN** no se genera una importancia ficticia ni se reentrena para resolverlo

### Requirement: Artefactos agregados con procedencia

La salida SHALL contener un gráfico bajo `reports/figures/` y un JSON con las diez importancias,
sus repeticiones, media y desviación, AUC original, tamaño de validación y procedencia de datos,
partición, paquete, código y entorno. SHALL excluir filas, identificadores, probabilidades
individuales, credenciales y rutas personales.

#### Scenario: Resultado publicable
- **WHEN** el cálculo completo supera las validaciones
- **THEN** sus artefactos permiten identificar recursos, métrica y configuración sin reconstruir pacientes

### Requirement: Gráfico e interpretación sin afirmaciones causales

El gráfico SHALL identificar validación, pérdida de AUC, las diez variables, línea de cero
y variación entre permutaciones. El informe SHALL incluir tres conclusiones basadas en el
resultado observado y explicar que correlación, selección previa del modelo e incertidumbre
limitan su interpretación; SHALL NOT presentar importancia como causalidad o efecto clínico.

#### Scenario: Lectura del gráfico
- **WHEN** una barra tiene mayor pérdida media de AUC que otra
- **THEN** se interpreta como mayor dependencia predictiva en esta validación, no mayor causa de ictus

### Requirement: Conservación de salidas previas y fallo explícito

El análisis SHALL rechazar destinos ya existentes sin sobrescribirlos. SHALL validar entradas
y cálculos antes de publicar salidas e informar de errores sin datos privados. SHALL NOT
modificar paquetes, manifiestos, resultados de evaluación final o registros MLflow.

#### Scenario: Hay evidencia previa en el destino
- **WHEN** existe el JSON o el gráfico solicitado
- **THEN** se rechaza el destino, se conserva su contenido y se pide otra ruta

#### Scenario: Probabilidad inválida
- **WHEN** la inferencia devuelve una salida incompatible
- **THEN** falla el análisis, sin sustituir el valor ni publicar importancias utilizables

### Requirement: Diagnóstico optativo sin revelar datos privados

La CLI SHALL ofrecer `--debug` para errores, manteniendo el modo normal sanitizado. El
diagnóstico SHALL identificar tipo de error y puntos del código propio sin mensajes de
excepciones, valores locales, líneas fuente ni rutas personales. Los avisos de carga SHALL
distinguir la diferencia conocida de commit de otros avisos sin imprimir contenido privado.

#### Scenario: Error con información privada y debug activo
- **WHEN** una excepción contiene una ruta o valor privado y se ejecuta con `--debug`
- **THEN** se conserva el código de fallo y se muestran solo diagnósticos sanitizados

#### Scenario: Aviso de procedencia conocido junto a otro aviso
- **WHEN** la carga informa de commit distinto y de un aviso adicional
- **THEN** la CLI identifica la procedencia y el aviso adicional por separado sin ocultarlos
