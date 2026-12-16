# patient-preprocessing Specification

## Purpose

Preparar los mismos predictores para baseline, red y futura API, sin aprender de datos
reservados, manteniendo categorías estables y trazabilidad de la imputación del IMC.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Requirements

### Requirement: Entrada de predictores separada del resultado

El sistema SHALL aceptar tablas con `age`, `avg_glucose_level`, `bmi`, `hypertension`,
`heart_disease`, `gender`, `ever_married`, `work_type`, `Residence_type` y `smoking_status`.
SHALL excluir `id` opcional y rechazar `stroke`, columnas adicionales, nombres duplicados,
columnas requeridas ausentes y tablas vacías. SHALL preservar el orden y número de filas.

#### Scenario: Identificador excluido sin eliminar pacientes
- **WHEN** se transforma una tabla válida con `id` y un paciente con `gender=Other`
- **THEN** se conserva el paciente, `id` no aparece en la salida y el orden no cambia

#### Scenario: Resultado real mezclado con los predictores
- **WHEN** la entrada contiene `stroke`
- **THEN** se rechaza con un error que solicita separar el resultado antes del preprocesado

### Requirement: Valores numéricos y nulos explícitos

El sistema SHALL exigir números finitos: edad no negativa, glucosa e IMC positivos,
y banderas `hypertension`/`heart_disease` iguales a 0 o 1. Solo `bmi` admite ausencia.
SHALL rechazar infinitos, booleanos, textos numéricos y nulos en los demás predictores.
Los errores SHALL identificar columna y causa sin incluir filas de pacientes.

#### Scenario: IMC ausente pero resto de datos válido
- **WHEN** `bmi` contiene una ausencia numérica o nulo y las otras columnas son válidas
- **THEN** se conserva la fila para imputación y no se convierte la ausencia en cero

#### Scenario: Entrada inválida
- **WHEN** edad es negativa, glucosa es infinita o una bandera vale 2
- **THEN** se rechaza la entrada por su condición concreta antes de transformarla

### Requirement: Catálogo externo con orden fijo

El sistema SHALL usar estos catálogos ordenados: `gender`=[Female,Male,Other];
`ever_married`=[No,Yes]; `work_type`=[Govt_job,Never_worked,Private,Self-employed,children];
`Residence_type`=[Rural,Urban]; `smoking_status`=[Unknown,formerly smoked,never smoked,smokes].
SHALL conservar etiquetas sin agruparlas, sin extraer categorías de validación/test.

#### Scenario: Categorías con significado diferente
- **WHEN** se transforman `Unknown`, `Other`, `children` y `Never_worked`
- **THEN** cada etiqueta conserva su columna, sin equivalencias inventadas ni descarte de filas

### Requirement: Categorías nuevas distinguidas de entradas inválidas

El sistema SHALL reservar todas las columnas del catálogo, aunque no observe una categoría
durante el ajuste. Al recibir después una categoría permitida no observada SHALL activar
su columna y emitir una advertencia por columna y llamada, sin modificar el ajuste.
SHALL rechazar etiquetas fuera del catálogo y no corregir escritura silenciosamente.

#### Scenario: Categoría válida ausente en entrenamiento
- **WHEN** el ajuste no contiene `Other` y una transformación sí
- **THEN** se activa la columna de `Other`, se conserva la anchura y se advierte que no hubo
  ejemplos de entrenamiento; no se certifica rendimiento para esa categoría

#### Scenario: Valor fuera del catálogo
- **WHEN** se recibe `Govt_jov`, `urban` o una cadena con espacios adicionales
- **THEN** se rechaza indicando la columna y los valores permitidos, sin sustituir el valor

### Requirement: Ajuste exclusivo de entrenamiento

El sistema SHALL aprender imputación, intervalos de edad y escalas solo de las filas de
entrenamiento suministradas. SHALL transformar sin reajustar y fallar si no está ajustado.
Los consumidores SHALL cargar la reserva compartida, separar `stroke` y seleccionar filas
antes del ajuste; no regenerar particiones ni ajustar con validación o test.

#### Scenario: Valores extremos reservados no alteran las estadísticas
- **WHEN** se modifican únicamente predictores de validación/test sintéticos y se repite el ajuste
  con el mismo entrenamiento
- **THEN** medianas, intervalos, escalas y nombres de salida permanecen iguales

#### Scenario: Transformaciones posteriores
- **WHEN** se transforma un lote después del ajuste
- **THEN** no cambian medianas, escalas, categorías observadas ni intervalos aprendidos

### Requirement: Mediana general e indicador de ausencia

El sistema SHALL ofrecer una estrategia de mediana general de IMC conocido en entrenamiento.
Ambas estrategias de IMC SHALL añadir siempre `bmi_missing` (1 ausente, 0 disponible),
conservar los IMC disponibles antes del escalado y rechazar un ajuste sin ningún IMC conocido.

#### Scenario: Mediana comprobable independientemente
- **WHEN** los IMC conocidos de entrenamiento son 20, 30 y 40 y falta otro
- **THEN** la estrategia general imputa 30, marca solo el ausente con 1 y conserva los demás
  valores antes de aplicar la escala aprendida

#### Scenario: No hubo ausencias durante el ajuste
- **WHEN** todos los IMC de entrenamiento están completos y falta uno en una transformación
- **THEN** la columna `bmi_missing` ya existe y ese caso recibe 1 y la mediana aprendida

### Requirement: Intervalos de edad aprendidos para estimar IMC

El sistema SHALL ofrecer otra estrategia con medianas por intervalos contiguos de edad,
aprendidos de edades e IMC conocidos de entrenamiento, nunca de `stroke` o `id`.
SHALL exigir 30 IMC conocidos por grupo aprendido y usar la mediana general cuando no
haya división útil. Los extremos de edad SHALL quedar cubiertos sin extrapolar IMC.

#### Scenario: Relación sintética entre edad e IMC
- **WHEN** entrenamiento sintético contiene dos rangos de edad suficientemente poblados con
  IMC distintos y una mejora interna frente a la mediana general
- **THEN** se aprenden intervalos y medianas que reflejan esa relación, sin cortes clínicos
  prefijados ni acceso a validación/test

#### Scenario: Sin evidencia para subdividir
- **WHEN** hay pocos IMC conocidos, edades constantes o no mejora el error interno
- **THEN** la variante utiliza la mediana general y registra el motivo, sin inventar grupos

### Requirement: Comparación interna reproducible de imputación

El sistema SHALL comparar la mediana general con candidatos de hasta 2, 3, 4 y 5 grupos,
mediante cinco particiones internas reproducibles (semilla 42) de IMC conocidos de
entrenamiento. SHALL excluir los valores ocultados del ajuste y medir error absoluto medio
en kg/m²; elegir el menor error y, en empate numérico, menos grupos.

#### Scenario: Valor ocultado no contribuye a su estimación
- **WHEN** se evalúa un pliegue interno con IMC conocidos ocultados
- **THEN** cortes, medianas y respaldo de ese pliegue se ajustan solo con los otros pliegues;
  el IMC ocultado se utiliza únicamente para calcular el error

#### Scenario: Comparación imposible por escasez
- **WHEN** hay menos de cinco IMC conocidos
- **THEN** se usa la mediana general sin reportar una comparación de cinco pliegues inexistente

### Requirement: Salida numérica común y estable

El sistema SHALL devolver una matriz densa finita `float32`, con 22 columnas:
edad, glucosa e IMC estandarizados en ese orden; hipertensión, cardiopatía y `bmi_missing`
sin escalar; después los 16 indicadores de los catálogos en su orden declarado.
SHALL exponer nombres de columnas y usar escala 1 para una variable constante.

#### Scenario: Mismos datos para consumidores diferentes
- **WHEN** baseline y red transforman el mismo lote con el mismo objeto ajustado
- **THEN** reciben la misma matriz, nombres y orden, sin preparar datos por separado

#### Scenario: Escala ajustada sin información reservada
- **WHEN** los valores continuos de entrenamiento son constantes y aparece otro valor al transformar
- **THEN** la salida es finita y se usa la escala aprendida de entrenamiento, sin reajuste

### Requirement: Estado reutilizable sin pacientes

El sistema SHALL permitir conservar y restaurar el objeto ajustado con su estrategia,
catálogo, nombres, estadísticas, categorías observadas y configuración de búsqueda.
SHALL excluir registros de pacientes del estado persistente. Restaurar el objeto SHALL
conservar transformaciones sin volver a ajustar; la serialización no certifica compatibilidad
entre versiones ni seguridad de archivos no confiables.

#### Scenario: Restauración local confiable
- **WHEN** se serializa y restaura un objeto ajustado en un archivo temporal propio
- **THEN** transformar el mismo lote produce igual salida y conserva las estadísticas,
  sin necesitar las filas originales
