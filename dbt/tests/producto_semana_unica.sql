-- Un producto no puede aparecer dos veces en la misma semana.
select codigo_producto, semana
from {{ ref('metricas_producto_semana') }}
group by codigo_producto, semana
having count(*) > 1
