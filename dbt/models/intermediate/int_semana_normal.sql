-- Mediana de unidades del producto en las semanas con venta anteriores a la prueba.
with semanal as (
    select codigo_producto, semana, sum(cantidad) as unidades
    from {{ ref('int_ventas') }}
    where fecha < '{{ var("inicio_prueba") }}'
    group by codigo_producto, semana
)

select codigo_producto, median(unidades) as unidades_semana_normal
from semanal
group by codigo_producto
