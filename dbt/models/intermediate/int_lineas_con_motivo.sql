-- Todas las líneas del original, cada una con un solo motivo de exclusión.
-- Si el motivo está vacío, la línea es demanda.
select
    l.* {{ menos(['motivo']) }},
    coalesce(
        l.motivo,
        v.motivo,
        case
            when l.cantidad >= {{ var('tope_unidades') }} and h.codigo_producto is null
                then 'pedido grande excepcional'
        end
    ) as motivo
from {{ ref('int_lineas_corregidas') }} as l
left join {{ ref('int_ventas_con_anulacion') }} as v using (linea_id)
left join {{ ref('int_productos_grandes_habituales') }} as h
    on h.codigo_producto = l.codigo_producto
