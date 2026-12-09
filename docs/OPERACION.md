# Operación

> Última revisión: 2026-12-09

## Entornos

Todo está en AWS, región `eu-central-1` (Fráncfort). La cuenta de AWS y los nombres de las pilas de
CloudFormation: pendientes de confirmar (no constan en el repositorio; los recursos llevan la etiqueta
`Project = silbon-bestsellers`).

| Entorno | URL | Dónde | Cómo se despliega |
|---|---|---|---|
| Producción | <https://bestsellers.silbon.es> (dominio propio del servicio de App Runner) | App Runner + clúster ECS con la tarea de recálculo + ECR; caché en Upstash Redis | a mano (ver abajo) |
| Anterior | `silbon-bestsellers-api.onrender.com` | Render (servicio web y cron) | migrado a AWS en octubre de 2026; si sigue activo: pendiente de confirmar |
| Pruebas | no hay | — | — |

## Despliegue

No hay pipeline; se hace a mano desde un equipo con credenciales de AWS:

1. Subir un zip del repositorio como `source.zip` al bucket de código de la pila de construcción
   (`aws/template-build.yaml`).
2. Lanzar el proyecto de CodeBuild: construye la imagen con el `Dockerfile` y la sube a ECR con las etiquetas de
   versión y `latest`.
3. Desplegar en App Runner (el servicio no se actualiza solo: `AutoDeploymentsEnabled: false`), o actualizar la
   pila `aws/template.yaml` con el parámetro `ImageTag`. La tarea de Fargate usa la misma imagen en su siguiente
   ejecución.

Los cambios de infraestructura se aplican actualizando las pilas de CloudFormation con las plantillas de `aws/`.

**Volver atrás:** desplegar en App Runner la imagen anterior de ECR (o actualizar la pila con el `ImageTag`
anterior).

## Configuración

Solo nombres. Los secretos están en AWS Systems Manager Parameter Store (`SecureString`, prefijo
`/silbon/bestsellers`) y App Runner y Fargate los leen al arrancar; el resto son parámetros de la pila.

| Nombre | Para qué | Dónde se guarda |
|---|---|---|
| `SHOPIFY_ADMIN_TOKEN` | Leer pedidos de la tienda | Parameter Store `/silbon/bestsellers/` |
| `INVENTORY_ADMIN_TOKEN` | Leer inventario y ubicaciones (app de inventario) | Parameter Store `/silbon/bestsellers/` |
| `SHOPIFY_API_SECRET` | Secreto de la app de la plantilla | Parameter Store `/silbon/bestsellers/` |
| `SNAPSHOT_SECRET` | Autorizar el recálculo (`/snapshot`) | Parameter Store `/silbon/bestsellers/` |
| `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | Caché en Upstash Redis | Parameter Store `/silbon/bestsellers/` |
| `SHOPIFY_SHOP_DOMAIN`, `INVENTORY_SHOP_DOMAIN` | Tienda (`silbon-store.myshopify.com`) | parámetros de la pila |
| `BESTSELLERS_TTL` | Vida de la caché en vivo (segundos; 3600) | parámetro de la pila |
| `WARMUP_ON_START` | Precargar la caché al arrancar | parámetro de la pila |
| `CORS_EXTRA_ORIGINS` | Orígenes adicionales permitidos | parámetro de la pila |
| `APP_PUBLIC_URL` | Dirección contra la que se lanza el recálculo y la precarga (`http://localhost:3000`) | fijado en la plantilla |
| `NODE_ENV`, `PORT` | Entorno y puerto | fijados en la plantilla |
| `BESTSELLERS_SNAPSHOT_DAYS`, `SNAPSHOT_BUDGET_MIN`, `SNAPSHOT_LIMITS`, `SNAPSHOT_DAYS`, `SNAPSHOT_TIMEOUT` | Ajustes opcionales del recálculo (por defecto 15 días, 20 min, 19/40/60/100, 7/15/30, 1800 s) | no se fijan (valores por defecto) |
| `SHOPIFY_API_KEY`, `SHOPIFY_APP_URL`, `SCOPES`, `SHOP_CUSTOM_DOMAIN` | Parte de app de la plantilla | no se fijan en AWS (la parte de app no se activa) |

## Copias de seguridad y recuperación

- No guarda datos que no se puedan regenerar: si se pierde la caché de Redis, el siguiente recálculo la vuelve a
  crear (mientras tanto, las consultas calculan en vivo y tardan más).
- Código en GitHub; imágenes en ECR.

## Monitorización y alertas

- App Runner: logs de la aplicación y comprobación de estado en `/health` (cada 10 s); reinicia la instancia si
  falla.
- Tarea de recálculo: logs en CloudWatch, grupo `/ecs/<pila>-snapshot` (30 días). Una respuesta con
  `complete:false` significa que se agotó el tiempo y quedan segmentos: basta con relanzarla.
- CodeBuild: logs en `/aws/codebuild/<pila>` (30 días).
- No hay alarmas definidas en las plantillas.

## Tareas programadas

| Tarea | Cuándo | Qué hace |
|---|---|---|
| Recálculo de más vendidos (`<pila>-snapshot`) | lunes y jueves, 07:00 UTC (EventBridge Scheduler, sin reintentos) | Arranca el servidor en Fargate y llama a `/snapshot` para todas las combinaciones de segmento, ventana y tamaño |

## Qué hacer si…

- **Las colecciones de «Más vendidos» salen vacías o tardan:** comprobar la última ejecución de la tarea de
  recálculo en sus logs y relanzarla (ejecutar la tarea de ECS a mano); comprobar que Upstash responde.
- **La consulta de stock en tiendas falla:** comprobar el token de inventario (si se ha revocado, Shopify responde
  401) y los logs de App Runner.
- **El servicio no arranca:** revisar los logs de App Runner; una variable de Parameter Store que falte impide
  arrancar el contenedor.
- **Caduca una credencial:** los tokens de Admin API de Shopify no caducan, pero se invalidan si se desinstala o
  regenera la app personalizada; se actualiza el parámetro en `/silbon/bestsellers/` y se vuelve a desplegar el
  servicio de App Runner. El token de Upstash se rota en Upstash y se actualiza igual.

## Costes

Recursos de pago: servicio de App Runner (1 instancia mínima), ejecuciones de Fargate (dos por semana), ECR,
CodeBuild, S3, CloudWatch Logs y la suscripción de Upstash Redis. Coste mensual: pendiente de confirmar.
