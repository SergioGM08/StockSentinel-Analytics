-- D-4: ventas sueltas unidas a su cancelación (mismo producto, cantidad, país y precio).
-- Quedan fuera las facturas ya anuladas enteras.
with lineas as (
    select
        linea_id, codigo_producto, cantidad, pais, precio, fecha_hora, true as es_venta
    from {{ ref('int_ventas') }}
    where factura not in (select factura_venta from {{ ref('int_facturas_anuladas') }})
    union all
    select linea_id, codigo_producto, -cantidad, pais, precio, fecha_hora, false
    from {{ ref('int_cancelaciones') }}
    where factura not in (select factura_cancelacion from {{ ref('int_facturas_anuladas') }})
),

{{ emparejar('lineas', ['codigo_producto', 'cantidad', 'pais', 'precio'], 'linea_id') }}

select
    p.id_venta as linea_venta,
    p.id_cancelacion as linea_cancelacion,
    case
        when p.fecha_cancelacion <= p.fecha_venta + interval 1 day then 'cancelada en un día'
        when p.cantidad >= n.unidades_semana_normal then 'cancelación tardía y grande'
        else 'devolución'
    end as tipo
from parejas as p
left join {{ ref('int_semana_normal') }} as n using (codigo_producto)
