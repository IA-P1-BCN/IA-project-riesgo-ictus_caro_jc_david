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

## 10/12/2026 · Reserva compartida y carga entre versiones (#14)

- David acepta la propuesta de Carolay: compartir solo el manifiesto de posiciones y
  permitir su lectura con otra versión de scikit-learn mediante aviso. La versión sigue
  registrando el entorno de generación; identidad, configuración e índices se validan antes
  del aviso. Esto no certifica compatibilidad de entrenamiento entre versiones.
- Se conserva la reserva existente, sin regeneración: SHA256
  `db4867b1a59dd43d96736815eec1223f5130b981ca6a3e48a46216fa75a4691a`, idéntico al registrado
  en los artefactos publicados de #65. Dos ejecuciones de `task data:split` conservan bytes,
  fecha e inodo, con 3066/1022/1022 filas. CSV intacto y excluido de Git.
- Regresión reproducida antes de corregir: cinco casos fallan por el rechazo de versión,
  incluida la comprobación de que un índice corrupto debe rechazarse por su propio motivo.
  Tras corregir pasan; se simulan versiones distintas, no se instalan versiones alternativas.
  Otra regresión demuestra que la regla anterior de Git excluía también el manifiesto.
- Verificación local: `task check` completo correcto, **83 tests**, macOS arm64, UID 501.
  La nueva política de Git permite solo el manifiesto y excluye CSV, otros JSON y temporales.
  No se ejecutan entrenamiento ni evaluación de test, ni se cambian dependencias o #65.
- Gitleaks sin hallazgos en el historial y en una copia de los 14 archivos de la corrección,
  incluidos cambios sin commit y el manifiesto, sin copiar el CSV. No es una garantía de
  ausencia absoluta de secretos ni un escaneo de cambios preparados para commit.
- Esta corrección no está publicada ni tiene CI propio todavía. Continúa pendiente de
  revisión humana; no se ha fusionado #64. Procedimiento: [guía](docs/particion.md).

## 11/12/2026 · Comprobación del origen del manifiesto (#14)

- El test del manifiesto compartido compara ahora su huella de CSV con la definición
  predeterminada de `scripts/data-fetch.sh`, sin duplicar esa constante ni necesitar el CSV.
- La regresión parte del manifiesto válido y simula únicamente una huella diferente de
  64 caracteres. Antes del ajuste no se rechazaba; después se detecta por el motivo esperado.
  La simulación no escribe el manifiesto real ni cambia las pertenencias.
- Se resumen los acuerdos sin estado de publicación de PR, quedando 56 de 60 líneas.
  Los créditos de esta entrega se concentran en la guía de partición, este registro y el
  historial; se conservan los créditos generales del equipo en el README.
- Verificación local: `task check` completo correcto, **84 tests**; tres casos específicos
  de manifiesto compartido correctos. Entorno macOS arm64, usuario no root. La guía recoge
  la comprobación sin CSV y sus efectos locales.
- Gitleaks sin hallazgos en historial y en los diez archivos de la corrección, sin copiar
  el CSV; no garantiza ausencia absoluta de secretos. Validación OpenSpec estricta correcta.
- Pendientes la confirmación de Juan Carlos y la aprobación formal. Estos ajustes aún no
  están publicados ni tienen CI propio. No se modifica la implementación local de #65.
