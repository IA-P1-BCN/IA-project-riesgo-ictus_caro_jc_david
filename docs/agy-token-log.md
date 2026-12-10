# Bitácora de Antigravity: utilidad y consumo

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode
para analizar la ejecución y redactar esta bitácora.

## Estado y objetivo

**AGY pausado en este trabajo:** no se realizarán nuevas llamadas sin autorización.
No se ha desinstalado, cerrado su sesión ni cambiado la configuración compartida.
Se evalúan por separado el ahorro de cuota GPT, el consumo de AGY y el consumo conjunto.
Mover trabajo de GPT a Gemini no demuestra por sí solo reducir el total de tokens.

## 2026-12-09 · Revisión preliminar de #14

Fuentes: registro local `.agent-usage.jsonl`, respuesta de la llamada, `scripts/agent.sh`
y comparación de las referencias Git. El registro local está ignorado por Git;
esta tabla conserva los contadores relevantes, no prompts ni credenciales.

| Dato reportado | Valor |
|---|---:|
| Modelo | `gemini-4-hydrogen-medium` |
| Modo | `review`, issue #14 |
| Entrada | 28.132 tokens |
| Salida | 3.152 tokens |
| Total reportado | 31.284 tokens |
| Razonamiento reportado | 2.744 tokens |
| Lectura de caché reportada | 46.227 tokens |
| Tiempo reportado | 24,09 segundos |
| `avoided_est` | 0 |

El total reportado coincide con entrada más salida. No sumar de nuevo razonamiento
o caché: el registro no demuestra que sean categorías adicionales independientes.
Tampoco proporciona una factura ni el consumo GPT de coordinación y corrección.

### Qué falló

1. **Base incorrecta:** el comando usó `main` local antiguo, no `origin/main` actualizado.
   Por eso incluyó cambios de datos y tests de Juan Carlos como si fueran parte de #14.
   El script usa el ancestro común con `BASE`; no garantiza que esa referencia esté fresca.
2. **Objetivo incorrecto:** el prompt pedía evaluar el cumplimiento de #14 implementada,
   pero solo existía un plan. AGY marcó como P0 la ausencia esperada de código y tests.
   Ese informe no demuestra un defecto de implementación ni equivale a aprobación del plan.
3. **Medición insuficiente:** `avoided_est` solo estima el recorte de notebooks mediante
   bytes/4. No mide GPT evitado. `SUCCESS` indica que la llamada terminó, no que su
   revisión fuera correcta o que el trabajo estuviera terminado.

Resultado: no se aceptó el informe como veredicto; hubo revisión adicional sin AGY.
No hay referencia medida de la misma tarea hecha solo con GPT: **ahorro neto no demostrado**.
No se atribuye toda la entrada al diff erróneo; no existe un desglose que lo permita.

### Revisión independiente del plan, sin AGY

- Se revisaron propuesta, requisitos, diseño y tareas contra #14 y las reglas de ML.
- El enfoque es coherente: estratificación, reserva previa al EDA, índices persistidos,
  identidad del CSV y preprocesado ajustado después, solo con entrenamiento.
- Los archivos de Juan Carlos son heredados, no código sobrante que deba retirarse.
- Antes de implementar, concretar en el diseño el esquema del manifiesto y qué ocurre
  al cargarlo con otra versión de scikit-learn: registrar la versión no define esa política.
- La generación del hash y la lectura de etiquetas deben corresponder al mismo contenido
  del CSV. Cubrir esa coherencia y el rechazo de `id` ausente en los tests de implementación.
- El aislamiento entre pacientes depende de que `id` identifique realmente pacientes;
  comprobar unicidad no demuestra esa procedencia. No prometer aislamiento clínico validado.
- Solo se ha revisado planificación. No existen código ni tests de partición que permitan
  declarar la implementación correcta. La validación OpenSpec comprueba forma, no ejecución.

## Protocolo propuesto para ahorrar (no activado)

1. Primero usar herramientas locales para hashes, formato, tests y resúmenes; no un modelo.
2. Delegar una tarea rutinaria S/M completa, con decisiones ya cerradas; no una llamada
   para cada función, documento o comprobación diminuta.
3. Verificar base y lista exacta de archivos antes del envío. No reenviar el historial,
   CSV, salidas de entrenamiento ni documentos ajenos. El wrapper actual añade todos
   los archivos nuevos no ignorados: una lista explícita requeriría modificarlo y probarlo.
4. Indicar si se revisa un plan o código terminado. No usar la revisión de código para planes.
5. Solicitar una respuesta corta: archivos cambiados, checks y pendientes. GPT revisaría
   el diff relevante una vez, sin volver a generar toda la solución.
6. Si una llamada falla por preparación, corregirla localmente; no encadenar reintentos
   ni trasladar otra vez todo el contexto. Una nueva llamada requiere decisión informada.

## Criterio de continuidad

Para un futuro piloto autorizado, registrar una referencia de trabajo comparable solo con
GPT y, en la vía delegada, todo GPT de preparación/revisión/corrección más todo AGY.
Mantener contadores y criterio de calidad comparables; los tokens de distintos proveedores
no equivalen necesariamente al mismo coste ni a la misma cantidad de trabajo.

Informar por separado: diferencia de tokens GPT, diferencia conjunta reportada,
tiempo, correcciones y calidad final. Una referencia estimada no prueba ahorro observado.
No repetir una tarea real ni consumir cuotas para crear una comparación sin autorización.

Si no hay reducción conjunta demostrable con calidad equivalente, no recomendar reactivar
AGY. Si aumenta el consumo o exige rehacer el trabajo, detener el piloto. Desinstalar o
cerrar sesión es una operación distinta de dejar de invocarlo, y se acordará por separado.

## Cómo comprobar esta bitácora

1. En `feat/14-stratified-data-split`, leer esta tabla y el registro local si está disponible.
   La lectura no llama a modelos ni escribe datos; sin el registro, la tabla es evidencia resumida.
2. Revisar `git diff origin/main --stat` y los archivos nuevos de `git status --short`:
   son lecturas locales. Los cambios heredados de Juan Carlos no deben aparecer como propios.
3. Ejecutar `task docs:check`: comprueba límites y enlaces locales, sin llamar a AGY.
   Si falla, corregir el enlace o presupuesto indicado, no pedir otra revisión a un modelo.
4. No ejecutar `task agent:review`, `task agent:exec` ni `task agent:usage` como parte
   de esta comprobación: los primeros consumen modelos y el último consulta su cuenta.
