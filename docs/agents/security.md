# Seguridad y datos

## Secretos

- `.env` nunca se sube (está en `.gitignore`). `.env.example` lleva solo nombres y valores
  ficticios, y se actualiza cuando aparece una variable nueva.
- Nada de tokens, contraseñas ni URLs con credenciales en código, notebooks, logs ni issues.
- **gitleaks** revisa lo que entra: el hook `pre-commit` (cambios preparados) y CI
  (historial completo, `task secrets`).
- Si se sube un secreto por error: se **revoca primero** y después se limpia. Borrar el commit
  no basta; el secreto ya está expuesto.

## Datos

- El CSV no se versiona. En `data/` solo se permite `splits/manifest.json`: posiciones de filas
  y metadatos, nunca registros de pacientes. El origen del CSV está en el enunciado.
- Licencia en Kaggle («Data files © Original Authors», uso educativo): **no se redistribuye** (ni en Git ni en releases); se obtiene con `task data:fetch`.
- El dataset es público, pero los datos que entren por la API o la app se tratan como datos de
  salud: **solo datos sintéticos** en pruebas, demos y en la base de datos (nivel avanzado).
- Nunca se suben salidas de MLflow con datos de entrada (`mlruns/` está en `.gitignore`).
- Los notebooks se suben sin salidas que muestren filas individuales; solo agregados.

## Agentes

- No leen ni imprimen `.env` ni ficheros de credenciales.
- No publican nada (push, PR, comentarios, releases) sin permiso explícito de la persona.

Ajuste del manifiesto: David Lafuente (`davidlafuentem`), con asistencia de IA mediante
OpenCode; se conservan las reglas de seguridad y las aportaciones del equipo.
