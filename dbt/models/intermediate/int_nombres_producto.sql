-- D-10: nombre más usado en los últimos 90 días con venta del producto.
with ventas as (
    select
        codigo_producto,
        descripcion,
        fecha_hora,
        max(fecha_hora) over (partition by codigo_producto) as ultima_venta
    from {{ ref('int_ventas') }}
),

recuento as (
    select codigo_producto, descripcion, count(*) as lineas, max(fecha_hora) as ultimo_uso
    from ventas
    where fecha_hora > ultima_venta - interval {{ var('dias_nombre_reciente') }} day
    group by codigo_producto, descripcion
),

ordenados as (
    select
        *,
        row_number() over (
            partition by codigo_producto order by lineas desc, ultimo_uso desc, descripcion
        ) as posicion
    from recuento
)

select codigo_producto, descripcion as nombre
from ordenados
where posicion = 1
