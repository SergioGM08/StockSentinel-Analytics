-- Todas las líneas del original, cada una con un solo motivo de exclusión.
-- Si el motivo está vacío, la línea es demanda.
select
    l.* exclude (motivo),
    coalesce(
        l.motivo,
        v.motivo,
        case
            when l.precio >= {{ var('veces_precio_imposible') }} * p.precio_habitual
                then 'total de un pedido como precio'
            when l.cantidad >= {{ var('tope_unidades') }} and h.codigo_producto is null
                then 'pedido grande excepcional'
        end
    ) as motivo
from {{ ref('int_lineas_clasificadas') }} as l
left join {{ ref('int_ventas_con_anulacion') }} as v using (linea_id)
left join {{ ref('int_productos_grandes_habituales') }} as h
    on h.codigo_producto = l.codigo_producto
left join {{ ref('int_precio_habitual') }} as p on p.codigo_producto = l.codigo_producto
