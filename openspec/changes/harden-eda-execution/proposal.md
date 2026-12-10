# Proposal

## Why

La revisión de #65 identifica lecturas de texto dependientes del sistema y publicaciones
incoherentes de grupos pequeños. El comando y las pruebas también duplican la ejecución
del notebook: una corrección podría aplicarse a uno y no al otro.

## What Changes

- Centralizar la ejecución secuencial de las celdas Python en una única función, usada
  por `task eda:run` y las pruebas, sin incorporar Jupyter ni un segundo análisis.
- Leer y escribir explícitamente en UTF-8 y reproducir mediante pruebas el fallo de
  interpretación cp1252, sin presentar una simulación como verificación nativa de Windows.
- Aplicar el límite de publicación aprobado por David: si alguna categoría tiene menos
  de 30 pacientes, omitir recuentos de ictus y tasas de toda esa variable. Conservar pacientes.
- **BREAKING:** retirar mínimos y máximos del resumen de edades por trabajo y publicar
  mediana solo para grupos de al menos 30 pacientes. El JSON cambia respecto al anterior.
- Declarar NumPy y Matplotlib directamente, actualizar el lockfile sin actualizaciones
  ajenas al alcance y regenerar los artefactos con el mismo CSV y manifiesto.
- Corregir el ocultamiento fijo del último eje para que una octava categoría no desaparezca.

## Capabilities

### New Capabilities

- `training-eda`: ejecución y publicación reproducibles del análisis de entrenamiento,
  con un único ejecutor y una política explícita de reducción de detalle en grupos pequeños.

### Modified Capabilities

Ninguna: no hay especificaciones archivadas del EDA. No se modifica la partición de #14.

## Impact

`src/eda.py`, Taskfile, notebook, tests, dependencias declaradas, lockfile, documentación
y artefactos de #65. La lógica del análisis permanece en el notebook, como única fuente
de sus cálculos. Se incorpora localmente #64 sin reescribir historia; su aprobación e
integración en `main` siguen pendientes. No se implementan #12/#13, no se entrena ni evalúa
el test, y no se autorizan commits, pushes, cambios remotos ni merge de PR.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
