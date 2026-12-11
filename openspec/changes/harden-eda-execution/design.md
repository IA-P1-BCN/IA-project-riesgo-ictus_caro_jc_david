# Design

## Context

Ver motivación y alcance en `proposal.md`. El heredoc de `eda:run` y el fixture
`executed_eda` contienen bucles de ejecución separados. El análisis vive en el notebook;
sus pruebas ya comparan estadísticas con entrenamiento sintético y usan centinelas en
validación/test. Esas comprobaciones deben conservarse.

La lectura cp1252 reproduce una huella distinta de las mismas fuentes UTF-8. El JSON
publicado conserva recuentos de ictus para grupos entre 5 y 29 y extremos de edad.
NumPy y Matplotlib se importan directamente, pero solo llegan como dependencias transitivas.

## Goals / Non-Goals

**Goals:** una sola ejecución de celdas compartida; texto estable entre codificaciones;
política coherente en todas las salidas; evidencia ligada a las fuentes ejecutadas.

**Non-Goals:** crear un motor general de Jupyter, ejecutar notebooks no confiables,
añadir aislamiento de seguridad, entrenar, imputar, cambiar la partición o garantizar
anonimato. No se toca el contrato de preprocesado #12 ni su implementación #13.

## Decisions

- Crear `src/eda.py` con `run_notebook(notebook_path)` y una entrada mínima para
  `python -m src.eda`. La función lee UTF-8, crea un diccionario de variables nuevo,
  ejecuta solo celdas de código en orden y devuelve ese diccionario para las pruebas.
  Los errores se propagan con archivo y número de celda. La función no guarda el notebook
  ni contiene cálculos del EDA. Se descarta un segundo ejecutor de tests y no hace falta
  añadir Jupyter/nbclient para celdas que son Python estándar.
- `task eda:run` invoca ese módulo y el fixture llama a esa misma función bajo su raíz
  sintética. `EDA_ROOT` conserva su finalidad de pruebas; no cambia el directorio real ni
  el manifiesto. El CSV real solo se utiliza en la reproducción local autorizada posterior.
- Declarar UTF-8 en todas las operaciones de texto afectadas, incluidas las del fixture.
  Las pruebas simularán cp1252 en las operaciones que omitan codificación y comprobarán
  primero que el fixture reproduce texto mal decodificado sin la corrección. La simulación
  no equivale a ejecutar Windows; la prueba nativa de Carolay seguirá siendo evidencia separada.
- Un único límite de publicación en el notebook, 30, gobierna categorías y medianas de
  edad. Si una variable contiene algún grupo menor, se suprimen todos sus resultados de
  ictus para evitar reconstrucción por resta dentro de esa variable. El umbral es una
  decisión de publicación, no un cálculo de anonimato ni suficiencia estadística.
  Se registra como propuesta pendiente de confirmación del equipo en los acuerdos.
  El coste concreto es omitir el desglose laboral completo por el grupo de siete pacientes;
  no se agrupan categorías para recuperarlo ni se modifica el contrato #12.
- `work_age` conserva categoría, `n` y mediana anulada bajo el límite; no calcula para
  publicación mínimos y máximos. La misma representación alimenta JSON y salida de texto.
  Los ejes categóricos se asignan explícitamente y solo se ocultan los realmente sobrantes.
- Declarar las bibliotecas ya usadas en `pyproject.toml` y regenerar `uv.lock` con uv,
  conservando las versiones resueltas cuando siguen siendo compatibles. Revisar cualquier
  cambio adicional antes de aceptarlo; no actualizar dependencias por apariencia.
- Añadir al JSON la huella del ejecutor, además de las huellas existentes. La fuente del
  ejecutor es el archivo del módulo importado, también con raíz sintética. El control de
  vigencia comprueba esa huella para no aceptar informes con un ejecutor distinto.

## Risks / Trade-offs

- Supresión no equivale a anonimato → no prometer protección frente a cruces de variables
  ni frente a copias del dataset público. Quitar valores de una revisión no borra el historial.
- Función que ejecuta Python → solo notebook confiable del proyecto; no es un sandbox.
- JSON modificado → documentar campos retirados y regenerar sus consumidores y artefactos.
- Gráficos distintos entre plataformas → separar pruebas de texto y contenido de una
  comprobación visual/nativa de Windows; no prometer identidad visual universal sin medirla.
- Cambios en la base → #64 se integró en `main` mediante `4e6252f`. Repetir checks tras
  incorporarla a esta rama; ello no equivale a aprobación de #65 ni de su política propuesta.

## Migration Plan

Primero pruebas sintéticas en rojo que alcancen los fallos reales; después función compartida
y correcciones, manteniendo los tests numéricos independientes. Preparar una copia local
verificada del CSV, sin imprimir registros; el manifiesto ya llega de #64. Regenerar JSON/SVG
dos veces y comprobar estabilidad, cifras generales y ausencia de cambios en CSV/manifiesto.
Actualizar guía y registro, y ejecutar `task check` y controles de secretos diferenciados.
No publicar ni revertir archivos del usuario para obtener un resultado correcto. Cualquier
recuperación posterior de código o artefactos se coordinará con el equipo; no se reescribe
historia compartida ni se afirma que puedan retirarse copias públicas anteriores.
