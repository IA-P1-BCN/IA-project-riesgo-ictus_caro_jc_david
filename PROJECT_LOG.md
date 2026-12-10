# Decisiones y aprendizaje del proyecto

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.
Registro breve de decisiones y evidencia; el estado del trabajo vive en las issues y el tablero.
Las guías contienen los procedimientos: no se duplican aquí.

## 09–10/12/2026 · Reserva reproducible (#14)

- Decisión: una partición estratificada persistida, no un reparto diferente por experimento.
  Se priorizaron más positivos en validación y test frente a una mayor muestra de entrenamiento.
- Identidad del CSV, configuración y pertenencias se verifican al cargar el manifiesto;
  no se transforma el dato original ni se elige una semilla mirando resultados de test.
- Evidencia inicial: 3066/1022/1022 filas, con 149/50/50 ictus registrados. Repetir el comando
  no cambia contenido ni fecha del manifiesto. Son controles de estratificación, no predicciones.
- La revisión inicial `1a434ae` pasó 66 tests locales y el
  [CI Linux](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/actions/runs/48497027161).
  Las pruebas de permisos locales corresponden a macOS arm64, usuario no root; no a Windows.
- Reproducción y límites: [docs/particion.md](docs/particion.md).

## 10/12/2026 · Respuesta técnica a revisión de #64

- Se retira la importación directa innecesaria de NumPy en la partición; se usan listas,
  sin añadir dependencias ni modificar el lockfile compartido.
- Se conservan controles de enteros: `42.0 == 42` no significa que ambos sean enteros.
- El test de redondeo documenta el segundo reparto de las 12 filas restantes; la antigua
  expresión elevaba 3,0000000000000004 a 4. La regresión no depende de que 15 × 0,2 sea inexacto.
- La carrera de publicación del test es simulada, no una prueba de concurrencia real.
  La escritura sin reemplazo se conserva; los sistemas sin enlaces duros fallan sin sobrescribir.
- Se sustituye el diario operativo por este registro. La evidencia anterior permanece en
  [el historial publicado](https://github.com/IA-P1-BCN/IA-project-riesgo-ictus_caro_jc_david/blob/1a434ae/PROJECT_LOG.md).
  Las decisiones de uso de agentes se remiten a [acuerdos](docs/agents/acuerdos.md).
- Verificación local posterior: `task check` completo correcto, **69 tests**; incluye
  regresiones de metadatos decimales y error de enlaces duros no soportados (simulado,
  con publicación alcanzada). Gitleaks del historial y cambios preparados, sin hallazgos.
  No equivale al CI de una revisión nueva todavía no publicada ni a aprobación humana.
