# 0003 · Listas de más vendidos precalculadas en Redis

- **Fecha:** 2026-03-25 (registrada el 2026-12-09 a partir del historial; la primera versión semanal es de 2025-11)
- **Estado:** aceptada

## Contexto

Calcular los más vendidos exige recorrer todos los pedidos pagados del periodo en la Admin API de Shopify, lo que
tarda minutos. Hacerlo cuando el visitante abre una colección dejaba la página sin pintar.

## Decisión

Un recálculo programado (hoy, lunes y jueves) guarda en Upstash Redis la lista de cada combinación de segmento,
ventana de días (7, 15, 30) y tamaño (19, 40, 60, 100), con claves estables. La API responde desde esas listas;
solo si una combinación no existe calcula en vivo y la guarda en caché. Las etiquetas a excluir se aplican al
servir, filtrando la lista precalculada.

## Consecuencias

- Respuesta inmediata para las colecciones de la web.
- Las listas pueden tener hasta tres o cuatro días de antigüedad.
- Las ventanas que ofrece el editor del tema y las que se precalculan tienen que coincidir; si no, la colección
  cae al cálculo en vivo.
