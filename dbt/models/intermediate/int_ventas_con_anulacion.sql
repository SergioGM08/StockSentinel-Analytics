-- D-4: marca las ventas que se tratan como error o pedido anulado.
select
    v.*,
    case
        when f.factura_venta is not null then 'factura cancelada entera'
        when e.tipo <> 'devolución' then e.tipo
    end as motivo
from {{ ref('int_ventas') }} as v
left join {{ ref('int_facturas_anuladas') }} as f on f.factura_venta = v.factura
left join {{ ref('int_lineas_emparejadas') }} as e on e.linea_venta = v.linea_id
