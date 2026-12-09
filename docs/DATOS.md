# Datos

> Última revisión: 2026-12-09

## Qué datos maneja

| Entidad / tabla | Qué contiene | Origen | ¿Datos personales? | Retención |
|---|---|---|---|---|
| Redis: `bestsellers:v7:snapshot:last<días>:<segmentos>:<tamaño>:online` | Lista ordenada de *handles* de los más vendidos y metadatos del cálculo | recálculo programado | no | se sobrescribe en cada recálculo (lunes y jueves) |
| Redis: claves de resultados en vivo | Listas calculadas a demanda para combinaciones sin precalcular | cálculo en vivo | no | `BESTSELLERS_TTL` (1 hora) |
| Caché en memoria del contenedor | Lo mismo, dentro de cada instancia | cálculo en vivo | no | hasta que se reinicia la instancia |
| SQLite `Session` (Prisma) | Sesiones de la parte de app de la plantilla | plantilla de Shopify | podría guardar nombre y email del usuario del admin que abriera la app | no se usa en AWS (fichero dentro del contenedor) |
| Logs (App Runner, CloudWatch) | Peticiones, progreso del recálculo y errores | la API | no | tarea de recálculo y construcción: 30 días; App Runner: pendiente de confirmar |

## Modelo de datos

No hay base de datos propia. Las listas se guardan en Redis con una clave estable que codifica la ventana de
días, los segmentos (ordenados), el tamaño y el canal. El esquema de sesiones de la plantilla está en
[`prisma/schema.prisma`](../prisma/schema.prisma).

## Flujos de datos

- **De Shopify (lectura):** pedidos pagados del periodo, de los que solo se usan las líneas (producto, cantidad,
  etiquetas, tipo), el canal de venta y si están cancelados; niveles de inventario por ubicación; nombre,
  dirección y teléfono de las tiendas.
- **Hacia el tema y el chat:** listas de *handles* de producto y tiendas con stock. No sale ningún dato de
  clientes.
- No escribe en Shopify ni envía datos a otros sistemas.

## Datos personales (RGPD)

No trata datos personales de clientes: de los pedidos solo se leen las líneas de producto, nunca el comprador,
su dirección ni su email. Los teléfonos y direcciones que devuelve son los de las tiendas de Silbon.

La parte de app de la plantilla podría guardar en SQLite el nombre y email de un usuario del admin de Shopify que
la abriera; en AWS no está activa.

## Exportaciones e informes

No genera exportaciones. Las respuestas de la API son públicas (listas de productos y stock por tienda).
