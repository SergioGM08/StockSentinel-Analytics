-- D-14: une cada pedido apuntado en dos líneas. La línea del importe pasa a tener las unidades
-- reales y su precio por unidad; la otra se excluye para no contarlas dos veces.
-- Si no aparece la línea de unidades, no se sabe cuántas fueron y se excluye la del importe.
select
    l.* replace (
        coalesce(i.unidades, l.cantidad) as cantidad,
        coalesce(l.importe / i.unidades, l.precio) as precio,
        case
            when u.linea_unidades is not null then 'unida a la línea con su importe'
            when i.linea_importe is not null and i.unidades is null
                then 'total de un pedido como precio'
            else l.motivo
        end as motivo
    ),
    l.cantidad as cantidad_original
from {{ ref('int_lineas_clasificadas') }} as l
left join {{ ref('int_pedidos_en_dos_lineas') }} as i on i.linea_importe = l.linea_id
left join {{ ref('int_pedidos_en_dos_lineas') }} as u on u.linea_unidades = l.linea_id
