# 0002 · De Render a AWS: API en App Runner y recálculo en ECS Fargate

- **Fecha:** 2026-10-23 (registrada el 2026-12-09 a partir del código y el historial)
- **Estado:** aceptada

## Contexto

El servicio nació en Render (servicio web más un cron que llamaba a `/snapshot`). En octubre de 2026 se trasladó
a AWS. El recálculo de los más vendidos puede durar hasta media hora, y App Runner corta las peticiones a los
120 segundos y congela la CPU del contenedor cuando no hay peticiones en curso.

## Decisión

- La API corre en **AWS App Runner** a partir de una imagen de ECR, con dominio propio `bestsellers.silbon.es`.
- El recálculo corre como **tarea programada de ECS Fargate** con la **misma imagen**: arranca el servidor dentro
  de su contenedor y se llama a sí mismo en `localhost`, sin pasar por App Runner.
- La imagen se construye en **CodeBuild** a partir de un zip del repositorio en S3 (no hace falta Docker en el
  portátil).
- Los secretos pasan a **SSM Parameter Store** (`/silbon/bestsellers`).

## Consecuencias

- Toda la infraestructura queda descrita en `aws/` (CloudFormation), en eu-central-1, como `plm-shopify-middleware` y
  el backend de `silbon-customer-tracking`.
- El despliegue es manual (zip, CodeBuild y despliegue en App Runner) mientras no haya pipeline.
- Los temas que llamaban a la dirección de Render deben apuntar a `bestsellers.silbon.es`.
