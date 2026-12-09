# Seguridad

> Última revisión: 2026-12-09
>
> Este documento describe los **controles** que tiene la aplicación. Los informes de auditoría, las
> vulnerabilidades abiertas y su plan de corrección no van aquí: están en la sala de datos (acceso restringido).

## Acceso de usuarios

No tiene usuarios. Las consultas de más vendidos y de stock por tienda son públicas por diseño (las hace el
navegador de cualquier visitante de la tienda) y solo devuelven información de catálogo y de tiendas. El
recálculo (`/snapshot`) exige un secreto propio (`SNAPSHOT_SECRET`) y responde 401 sin él.

El acceso a la cuenta de AWS (consola, despliegues) se gestiona en AWS IAM; quién lo tiene está pendiente de
confirmar.

## Roles y permisos

| Identidad | Qué puede hacer |
|---|---|
| Cualquier visitante | Consultar más vendidos y stock por tienda |
| Portador de `SNAPSHOT_SECRET` (la tarea programada) | Lanzar el recálculo |
| Rol de instancia de App Runner y rol de ejecución de la tarea | Leer **solo** los parámetros `/silbon/bestsellers/*` (y descifrarlos con la clave de SSM) |
| Rol de acceso de App Runner | Descargar la imagen de ECR |
| Rol del programador | Lanzar **solo** la definición de tarea del recálculo en su clúster |
| Rol de CodeBuild | Leer el zip del bucket de código, escribir sus logs y subir imágenes a su repositorio de ECR |

## Secretos y credenciales

| Credencial | Para qué | Dónde se guarda | Caduca / se rota |
|---|---|---|---|
| Token de Admin API (pedidos) | Calcular los más vendidos | Parameter Store `/silbon/bestsellers/SHOPIFY_ADMIN_TOKEN` | no caduca; se invalida al regenerar o desinstalar la app personalizada |
| Token de Admin API (inventario) | Stock por tienda | Parameter Store `/silbon/bestsellers/INVENTORY_ADMIN_TOKEN` | igual que el anterior |
| Secreto de la app de la plantilla | Parte de app (no activa) | Parameter Store `/silbon/bestsellers/SHOPIFY_API_SECRET` | a demanda, en el panel de Shopify |
| Secreto del recálculo | Proteger `/snapshot` | Parameter Store `/silbon/bestsellers/SNAPSHOT_SECRET` | a demanda |
| URL y token de Upstash Redis | Caché | Parameter Store `/silbon/bestsellers/UPSTASH_*` | a demanda, en Upstash |

- Los parámetros son `SecureString` (cifrados con KMS) y App Runner/Fargate los inyectan al arrancar; no están en
  la imagen ni en el repositorio. `.env` está excluido en `.gitignore`.
- El script de recálculo oculta el secreto en sus logs.

## Protección de la aplicación

- **Solo lectura sobre Shopify:** la API no escribe en la tienda.
- **CORS:** solo se devuelven cabeceras de origen permitido para `silbonshop.com`, `www.silbonshop.com`,
  `silbon-store.myshopify.com`, `admin.shopify.com` y los orígenes extra configurados; solo `GET` y `OPTIONS`.
- **Límites de entrada:** el tamaño de la lista está acotado (máximo 60 en la API) y la ventana de días a 365.
- **Red:** HTTPS gestionado por App Runner con dominio propio; la tarea de recálculo solo tiene tráfico de salida
  (su grupo de seguridad no admite entradas).
- **Contenedor:** imagen `node:20-alpine` con dependencias de producción (`npm ci --omit=dev`).
- **Infraestructura como código:** roles IAM acotados a los recursos concretos en `aws/template.yaml` y
  `aws/template-build.yaml`; el bucket de código bloquea el acceso público y caduca versiones antiguas a los 30 días.

## Registro y auditoría

- Logs de App Runner, de la tarea de recálculo (30 días) y de CodeBuild (30 días) en CloudWatch.
- Las acciones sobre la cuenta de AWS quedan en los registros de AWS (CloudTrail), según la configuración de la cuenta.

## Dependencias y análisis automáticos

- Dependencias fijadas en `package-lock.json`.
- El workflow [`documentacion.yml`](../.github/workflows/documentacion.yml) comprueba la documentación en cada PR.
