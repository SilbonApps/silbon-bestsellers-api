# Arquitectura

> Última revisión: 2026-12-09

## Visión general

```mermaid
flowchart LR
  navegador([Visitante de silbonshop.com]) -->|"GET /api/bestsellers<br/>GET /api/store-availability"| apprunner["API<br/>AWS App Runner<br/>bestsellers.silbon.es"]
  chat[["Chat de atención al cliente<br/>(silbon-customer-tracking)"]] -->|GET /api/store-availability| apprunner
  apprunner <-->|caché y listas precalculadas| redis[("Upstash Redis")]
  apprunner -->|"Admin API<br/>pedidos · inventario · ubicaciones"| shopify[["Shopify<br/>silbon-store"]]
  sched([EventBridge Scheduler<br/>lunes y jueves 07:00 UTC]) --> fargate["Tarea ECS Fargate<br/>misma imagen"]
  fargate -->|"GET /snapshot (localhost)"| fargate
  fargate --> redis
  fargate --> shopify
  codebuild["CodeBuild"] -->|imagen| ecr[("Amazon ECR")]
  ecr --> apprunner
  ecr --> fargate
```

- **Más vendidos:** el tema pide `/api/bestsellers` con el segmento, el tamaño y la ventana de días. Con
  `channel=online` la respuesta sale de la lista precalculada en Redis (si se piden etiquetas a excluir, se
  filtra con una consulta corta a Shopify). Si no hay lista, se calcula en vivo recorriendo los pedidos pagados
  del periodo y se guarda en caché (memoria del contenedor y Redis).
- **Recálculo:** una tarea programada de Fargate arranca el servidor dentro de su propio contenedor y llama a
  `/snapshot` contra `localhost`. Así un recálculo que puede durar media hora no pasa por App Runner, que corta
  las peticiones a los 120 s (ver [decisión 0002](decisiones/0002-aws-app-runner-y-fargate.md)).
- **Stock en tiendas:** `/api/store-availability` consulta en Shopify los niveles de inventario de la variante
  por ubicación y las fichas de las ubicaciones (dirección y teléfono), y devuelve las tiendas con stock.

## Componentes

| Componente | Tecnología | Qué hace | Dónde corre |
|---|---|---|---|
| API | Node.js 20, React Router 7 (`react-router-serve`), TypeScript | Rutas `/api/bestsellers`, `/api/store-availability`, `/snapshot`, `/health` | AWS App Runner (0,25 vCPU, 0,5 GB, 1-2 instancias), dominio `bestsellers.silbon.es` |
| Recálculo de más vendidos | Misma imagen, `scripts/snapshot-task.sh` | Precalcula las listas por segmento, ventana y tamaño | ECS Fargate (0,5 vCPU, 1 GB), lanzado por EventBridge Scheduler |
| Caché | Upstash Redis (API REST) | Listas precalculadas y resultados en vivo | Upstash (servicio externo) |
| Construcción | AWS CodeBuild | Construye la imagen Docker a partir de un zip del repositorio en S3 | pila de `aws/template-build.yaml` |
| Registro de imágenes | Amazon ECR | Imagen `silbon-bestsellers-api` (etiquetas `latest` y de versión) | eu-central-1 |
| Parte de app de Shopify | `@shopify/shopify-app-react-router`, Prisma + SQLite | Panel incrustado, OAuth y webhooks de la plantilla | no se activa en AWS (faltan las credenciales de app a propósito) |

Infraestructura en [`aws/template.yaml`](../aws/template.yaml) y [`aws/template-build.yaml`](../aws/template-build.yaml)
(CloudFormation).

## Integraciones con otros sistemas

| Sistema | Sentido | Cómo | Qué datos | Frecuencia |
|---|---|---|---|---|
| Shopify (tienda `silbon-store`) | lectura | Admin API GraphQL (`2024-10`) con el token de app personalizada `SHOPIFY_ADMIN_TOKEN` | pedidos pagados (solo líneas: producto, cantidad, etiquetas, tipo, canal y cancelación) | recálculo dos veces por semana y cálculos en vivo |
| Shopify (inventario) | lectura | Admin API GraphQL y REST (`locations.json`) con `INVENTORY_ADMIN_TOKEN` (otra app; si no existe, se usa el anterior) | niveles de inventario por ubicación; nombre, dirección y teléfono de las tiendas | en cada consulta de stock |
| Upstash Redis | ambos | API REST con token | listas de *handles* y metadatos | en cada consulta y recálculo |
| Tema de la tienda | lectura (consume la API) | `fetch` desde el navegador | más vendidos y stock por tienda | en cada visita a esas páginas |
| Chat de atención al cliente (`silbon-customer-tracking`) | lectura (consume la API) | `GET /api/store-availability` | stock por tienda | cuando un cliente lo pregunta |

### App de Shopify, ámbitos y webhooks

| | |
|---|---|
| App de la plantilla | «bestsellers-api» ([`shopify.app.toml`](../shopify.app.toml)), incrustada, URL de ejemplo (`example.com`) |
| Ámbitos declarados | `write_products` (el valor de la plantilla) |
| Webhooks declarados | `app/uninstalled` y `app/scopes_update` (los de la plantilla) |
| Extensiones | ninguna (`extensions/` vacío) |
| Tokens que usa la API de verdad | tokens de Admin API de apps personalizadas de la tienda (`SHOPIFY_ADMIN_TOKEN`, `INVENTORY_ADMIN_TOKEN`); sus ámbitos exactos están pendientes de confirmar (como mínimo lectura de pedidos, productos, inventario y ubicaciones) |

## Decisiones técnicas relevantes

En [`decisiones/`](decisiones/): API en App Runner y recálculo en Fargate tras salir de Render
([0002](decisiones/0002-aws-app-runner-y-fargate.md)) y listas de más vendidos precalculadas en Redis
([0003](decisiones/0003-listas-precalculadas-en-redis.md)).

## Deuda técnica conocida

- La parte de app de Shopify (panel de ejemplo «Generate a product», OAuth, webhooks, sesiones en SQLite dentro del
  contenedor) es la de la plantilla y no se usa; convendría retirarla o documentar su propósito.
- `app/routes/api.bestsellers-snapshot.ts` es un borrador que llama a funciones que no existen.
- La lógica de segmentos está duplicada en `api.bestsellers.ts` y `snapshot.ts` (ya divergió una vez).
- La versión de la Admin API (`2024-10`) está fija en el código y está desfasada.
- Ficheros sin uso en la raíz: volcados Repomix (`bestsellers`, `bestsellers6`) y `.DS_Store`.
- Sin tests ni CI; el despliegue es manual (zip a S3, CodeBuild y despliegue en App Runner).
- Los temas pueden seguir apuntando a la dirección antigua de Render (`silbon-bestsellers-api.onrender.com`), p.
  ej. el tema `silbon-redesign`; hay que cambiarlos a `bestsellers.silbon.es`.
