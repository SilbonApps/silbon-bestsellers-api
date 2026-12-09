# API de más vendidos y stock en tiendas (silbon-bestsellers-api)

> Calcula los «Más vendidos» de la tienda online y dice en qué tiendas físicas hay stock de una talla.
> Estado: **producción** · Criticidad: **media** · Responsable: Sistemas · Aplicaciones.
> Ficha completa: [`catalogo.yaml`](catalogo.yaml).

## Para qué sirve

La tienda online de Silbon (Shopify) tiene colecciones de «Más vendidos» para hombre, mujer, teens, niño y niña.
Shopify no las calcula solo, así que este servicio repasa los pedidos online pagados de los últimos días (7, 15
o 30, a elegir en el editor del tema) y devuelve los productos más vendidos de cada segmento. Para que la web no
espere, dos veces por semana precalcula esas listas y las guarda en una caché.

Además, responde a «¿en qué tienda está esta talla?»: dado un SKU o una variante, devuelve las tiendas físicas
con stock (dirección y teléfono), con filtro por provincia. Lo usan la ficha de producto de la web y el chat de
atención al cliente (repositorio `silbon-customer-tracking`).

Si dejara de funcionar, la tienda seguiría vendiendo, pero las colecciones de «Más vendidos» se quedarían sin
productos o tardarían mucho en cargar, y la consulta de stock en tiendas fallaría.

## Funcionalidades principales

- **`GET /api/bestsellers`**: lista de *handles* de producto más vendidos por segmento (`man`, `woman`, `teens`,
  `kids`, `girl`), ventana de días, canal (`online`) y etiquetas a excluir; responde desde la lista precalculada
  o, si no existe, calcula en vivo y lo guarda en caché.
- **`GET /api/store-availability`**: tiendas con stock disponible de un SKU o variante, con dirección, teléfono y
  filtro por provincia; incluye un aviso específico para El Corte Inglés.
- **`GET /snapshot`** (protegido con secreto): recalcula y guarda las listas para todas las combinaciones de
  segmento, ventana (7, 15, 30 días) y tamaño (19, 40, 60, 100).
- **`GET /health`**: comprobación de estado.
- Reglas de segmentación por etiquetas y tipo de producto (p. ej. niño no incluye niña; teens exige su etiqueta;
  se excluyen los pedidos cancelados y los productos con las etiquetas indicadas, p. ej. de precio especial).

El repositorio parte de la plantilla oficial de apps de Shopify (React Router). La parte de «app» de la plantilla
(panel incrustado en el admin, inicio de sesión OAuth y webhooks) sigue siendo la de ejemplo y en AWS no se
activa; lo que se usa es la API anterior.

## Cómo está hecha (resumen)

| | |
|---|---|
| Tecnología | Node.js 20 (imagen `node:20-alpine`), React Router 7 (servidor), TypeScript; Prisma con SQLite solo para la parte de app de la plantilla |
| Dónde corre | AWS App Runner en eu-central-1 (API, 1-2 instancias) y ECS Fargate (recálculo programado); imagen en Amazon ECR construida con CodeBuild |
| Datos | Lee pedidos, inventario y ubicaciones de Shopify; guarda las listas en Upstash Redis |
| Acceso | Consultas públicas (CORS limitado a los dominios de la tienda); recálculo con secreto |
| URL | producción: <https://bestsellers.silbon.es> · pruebas: no hay |

Detalle: [arquitectura](docs/ARQUITECTURA.md) · [operación](docs/OPERACION.md) · [datos](docs/DATOS.md) ·
[seguridad](docs/SEGURIDAD.md) · [decisiones](docs/decisiones/) · [cambios](CHANGELOG.md).

## Arrancarla en local

Requisitos: Node.js 20.19+ o 22.12+ y un `.env` (fuera de git) con las variables de
[`docs/OPERACION.md`](docs/OPERACION.md#configuración); los valores reales están en AWS Parameter Store.

```bash
npm ci
npm run setup          # prisma generate + migraciones (SQLite local, solo para la parte de app)
npm run build && npm run start    # servidor en http://localhost:3000
npm run snapshot       # lanza el recálculo contra APP_PUBLIC_URL (necesita SNAPSHOT_SECRET)
npm run typecheck && npm run lint
```

Con el Shopify CLI (`npm run dev`) se puede levantar además la parte de app de la plantilla contra una tienda de
desarrollo; no hace falta para la API.

## Estructura del repositorio

- `app/routes/` — rutas: `api.bestsellers.ts`, `api.store-availability.ts`, `snapshot.ts`, `health.ts`; el resto
  (`app.*`, `auth.*`, `webhooks.*`, `_index`) son de la plantilla de Shopify. `api.bestsellers-snapshot.ts` es un
  borrador sin terminar.
- `app/shopify.server.js` — configuración de la app de Shopify (se inicializa solo si hay credenciales de app) y
  precarga de caché al arrancar.
- `scripts/` — `run-snapshot.mjs` (lanza `/snapshot`) y `snapshot-task.sh` (lo que ejecuta la tarea de Fargate).
- `aws/` — infraestructura en AWS (CloudFormation): `template.yaml` (App Runner, Fargate, programación) y
  `template-build.yaml` (CodeBuild y bucket de código).
- `Dockerfile` — imagen única para la API y la tarea programada.
- `prisma/` — esquema de sesiones de la plantilla (SQLite).
- `bestsellers`, `bestsellers6` — volcados del código en un solo fichero (Repomix) para consultas con IA; no se usan.
- `.mcp.json`, `.cursor/`, `.gemini/`, `.graphqlrc.js` — ayudas de desarrollo de la plantilla.
- `docs/` — documentación; el README original de la plantilla de Shopify está en
  [`docs/plantilla-shopify.md`](docs/plantilla-shopify.md).
