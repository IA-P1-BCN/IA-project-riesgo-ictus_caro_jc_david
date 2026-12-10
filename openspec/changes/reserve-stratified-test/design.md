# Design

## Context

Ver `proposal.md` para motivación y alcance. No existe aún código en `src/` ni un contrato
de preprocesado aprobado. Hay scikit-learn, pandas y pytest en las dependencias actuales.
`scripts/data-fetch.sh` es la fuente del hash aprobado para descargar el CSV;
El CSV y los demás datos están ignorados por Git; únicamente el manifiesto compartido
será una excepción. No se copiará ese hash como otra constante mantenida.

## Goals / Non-Goals

**Goals:** crear y reutilizar índices sin transformar variables; permitir que el EDA lea
solo entrenamiento; tests aislados sin red ni registros reales.

**Non-Goals:** implementar #12 o #13, entrenar, imputar, ajustar umbrales, hacer
sobremuestreo, acceder al test para evaluar, publicar archivos o cambiar el tablero.

## Decisions

- `src/split.py` contendrá la configuración por defecto y funciones de generación,
  persistencia y carga validada. Propuesta de ejecución: `task data:split`, que invocará
  `uv run python -m src.split`. Los comandos y nombres aquí descritos todavía no existen.
- Dos divisiones estratificadas con semilla 42: reservar primero 20 % de test y después
  25 % del 80 % restante para validación. Resultado: 60/20/20. Se dividen posiciones,
  sin ajustar ningún preprocesador. Alternativa descartada: dividir después de imputar,
  porque permitiría usar información de validación o test en el ajuste.
- Guardar un JSON en `data/splits/manifest.json`, con listas `train`, `validation`, `test`
  y metadatos definidos en la especificación. Índices basados en la posición original,
  desde cero. El hash detecta también cambios de orden. Alternativa descartada:
  tres copias CSV, porque duplican datos y pueden divergir.
- Preparar para Git el manifiesto existente con los mismos bytes, sin regenerarlo ni
  modificar el CSV. Todos los consumidores reutilizarán ese archivo compartido, en lugar
  de depender de una generación independiente en cada equipo. La excepción de Git debe
  permitir solo ese JSON y mantener excluidos el CSV, otros manifiestos y temporales.
- Comprobar el manifiesto al cargarlo: tipos de índices (enteros, no booleanos), límites,
  cobertura, intersecciones, tamaños y proporciones. Nunca sobrescribir uno existente
  incompatible. Escribir un resultado nuevo de forma atómica y sin reemplazar destinos
  existentes; confirmar ausencia de archivos parciales ante errores.
- Registrar la versión de scikit-learn y conservar índices; la semilla por sí sola no
  garantiza la misma división entre distintas versiones. La identidad es el manifiesto,
  no volver a ejecutar el algoritmo en cada notebook.
- Esquema JSON v1: `schema_version`, `dataset` (`sha256`, `n_rows`), `config`
  (`seed`, `fractions`), `sklearn_version` e `indices` (`train`, `validation`, `test`).
  La versión registrada debe ser texto no vacío. Si difiere de la instalada, la carga
  emitirá un aviso después de validar identidad, configuración e índices, sin regenerarlos
  ni reescribir el archivo. La versión del entorno sigue siendo relevante al generar;
  no se exige para reutilizar las posiciones ya guardadas.
- Leer el CSV una sola vez por operación; calcular su hash y extraer las etiquetas
  de esos mismos bytes. No hay una segunda lectura que pueda describir otro contenido.
- Entrada predeterminada: `data/stroke.csv`; admitir rutas de entrada y destino para
  pruebas y reproducción aislada. El comando no descarga ni publica datos.
- Verificar identificadores de pacientes repetidos, si existe `id`, antes de producir
  la división. Si los hay, detenerse e informar: habrá que acordar una división por paciente,
  no borrar filas ni cambiar la estrategia silenciosamente. Cubrirlo en tests y especificación.

## Risks / Trade-offs

- Pocos positivos en test → informar después de recuentos e incertidumbre; no cambiar
  la partición tras ver resultados. No se prometen métricas concretas.
- Menos filas de entrenamiento que con 70/15/15 → decisión aceptada por David para dar
  más casos a validación y test; falta confirmación del resto del equipo.
- #14 depende formalmente de #12 → David autorizó adelantar la reserva; no afirmar que
  el contrato completo esté aprobado ni alterar dependencias remotas sin autorización.
- Guardar índices no impide físicamente consultar el test → distinguir regla metodológica
  de control técnico de acceso. Los consumidores deben respetar la reserva.

## Migration Plan

No hay particiones previas conocidas. Crear primero tests con fixtures sintéticos y después
el módulo. Para uso real, disponer del CSV verificado, generar el manifiesto una vez y
reutilizarlo. No generar otra partición en #8. No eliminar o reemplazar un manifiesto existente
para conseguir otro resultado; cualquier cambio posterior exige acuerdo y trazabilidad.

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
