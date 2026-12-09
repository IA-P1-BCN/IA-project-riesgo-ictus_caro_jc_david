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

- El CSV no se versiona: `data/` está en `.gitignore`. El origen está en el enunciado.
- Licencia en Kaggle: «Data files © Original Authors» y «(Confidential Source) - Use only for
  educational purposes». Decisión del equipo (09/12): copia en la release `dataset-v1`, con
  esas condiciones en sus notas; **solo uso educativo y citando al autor** (fedesoriano).
  Nunca en Git. `task data:fetch` la baja de ahí y, si falla, de Kaggle.
- El dataset es público, pero los datos que entren por la API o la app se tratan como datos de
  salud: **solo datos sintéticos** en pruebas, demos y en la base de datos (nivel avanzado).
- Nunca se suben salidas de MLflow con datos de entrada (`mlruns/` está en `.gitignore`).
- Los notebooks se suben sin salidas que muestren filas individuales; solo agregados.

## Agentes

- No leen ni imprimen `.env` ni ficheros de credenciales.
- No publican nada (push, PR, comentarios, releases) sin permiso explícito de la persona.
