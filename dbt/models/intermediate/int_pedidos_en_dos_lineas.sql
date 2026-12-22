-- D-14: pedidos apuntados en dos líneas de la misma factura y producto. Una lleva las unidades a
-- precio 0 y la otra, el importe total como si fuera el precio de una unidad.
with con_importe as (
    select l.linea_id, l.factura, l.codigo_producto
    from {{ ref('int_lineas_clasificadas') }} as l
    inner join {{ ref('int_precio_habitual') }} as p using (codigo_producto)
    where l.motivo is null
        and l.precio >= {{ var('veces_precio_imposible') }} * p.precio_habitual
),

con_unidades as (
    select linea_id, factura, codigo_producto, cantidad
    from {{ ref('int_lineas_clasificadas') }}
    where motivo = 'cantidad o precio no positivos' and precio = 0 and cantidad > 0
)

select
    i.linea_id as linea_importe,
    u.linea_id as linea_unidades,
    u.cantidad as unidades
from con_importe as i
left join con_unidades as u using (factura, codigo_producto)
