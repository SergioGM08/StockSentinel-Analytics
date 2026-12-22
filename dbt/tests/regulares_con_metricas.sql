-- Todos los productos regulares tienen métricas y venta media.
select p.codigo_producto
from {{ ref('dim_producto') }} as p
left join {{ ref('metricas_producto') }} as m using (codigo_producto)
where p.es_regular and m.venta_media is null
