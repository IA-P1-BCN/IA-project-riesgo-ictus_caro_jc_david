# Despliegue en Render (#42, #43)

La misma imagen de [Docker](docker.md), publicada en [Render](https://render.com) para
enseñar la API sin depender de un portátil. Render construye el `Dockerfile` de la raíz con
la configuración de `render.yaml` (un *Blueprint*) y sirve la API por HTTPS en una URL
`https://<nombre>.onrender.com`.

## Aviso: es una URL pública

Cualquiera con la URL puede llamar a `/predict` y abrir `/docs`; no hay autenticación.
**Solo pacientes inventados**, igual que en local ([security](agents/security.md)). En Render la
API no guarda entradas ni predicciones: `render.yaml` no define `PREDICTIONS_DB`, que
activa el registro SQLite de #40 solo en local (un test lo impide). Tampoco hay log de
acceso. No es un servicio clínico. Si deja de hacer falta, suspender o borrar el servicio en Render.

## Configuración: `render.yaml`

| Campo | Valor | Por qué |
|---|---|---|
| `runtime` / `plan` | `docker` / `free` | La imagen de #39; plan gratuito: 512 MB y 0,1 CPU |
| `region` / `branch` | `frankfurt` / `main` | La más cercana; solo se despliega lo fusionado |
| `healthCheckPath` | `/health` | Render solo da por bueno un despliegue que responde |
| `autoDeployTrigger` | `commit` | Cada merge en `main` vuelve a desplegar |
| `PORT` | `10000` | El `Dockerfile` escucha en `$PORT` (8000 si no existe) |
| `MODEL_PACKAGE_DIR` | paquete final | El mismo que lleva la imagen |
| `MALLOC_ARENA_MAX`, `OMP_NUM_THREADS`, `TF_NUM_*_THREADS` | `2`, `1`, `1` | Menos memoria: el plan tiene 512 MB |

Todo son variables de entorno con valores fijos y públicos: no hay secretos que configurar,
ni en Git ni en Render. `tests/test_docker.py` comprueba que siga así.

## Desplegar (una vez, desde la cuenta de Render)

1. Entrar en <https://dashboard.render.com> con GitHub y dar acceso al repositorio.
2. **New → Blueprint**, elegir este repositorio y la rama `main`. Render lee `render.yaml` y
   propone el servicio `riesgo-ictus-api` en el plan gratuito; confirmar con **Apply**.
3. Esperar al primer despliegue (la construcción tarda varios minutos: TensorFlow pesa).
   Debe acabar en *Live*. La URL aparece arriba en la página del servicio.
4. Comprobar: `task render:check URL=https://<nombre>.onrender.com` → `ok`. La raíz de la URL
   abre el formulario de demostración, que llama a `/predict`.
5. Probar `/predict` con el paciente inventado de [docs/api.md](api.md), cambiando
   `http://127.0.0.1:8000` por la URL. Se espera la misma respuesta que en local.

## Límites del plan gratuito

- **Se duerme** tras 15 minutos sin tráfico; la primera petición tarda alrededor de un minuto.
  Antes de una demo, lanzar `task render:check` un par de minutos antes.
- **Memoria justa.** Probado en local con los mismos límites (`docker run --memory 512m
  --cpus 0.1` y las variables de arriba): arranca en menos de 90 s, unos 380–480 MB tras
  20 predicciones, sin quedarse sin memoria. Si Render lo reinicia por memoria, el plan
  Starter tiene más, pero es de pago y lo decide el equipo.
- 750 horas gratuitas al mes por cuenta; el servicio dormido no las gasta.
- Render puede reiniciar un servicio gratuito en cualquier momento: no sirve para producción.
