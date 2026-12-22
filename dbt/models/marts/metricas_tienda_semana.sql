-- Cifras de toda la tienda por semana. La semana incompleta del final queda fuera (D-9).
select
    d.semana,
    any_value(d.tramo) as tramo,
    count(v.linea_id) > 0 as abierta,
    coalesce(sum(v.cantidad), 0) as unidades,
    coalesce(sum(v.importe), 0) as importe,
    count(distinct v.factura) as facturas,
    count(distinct v.codigo_producto) as productos_vendidos,
    sum(v.importe) / nullif(count(distinct v.factura), 0) as importe_por_factura
from {{ ref('dim_fecha') }} as d
left join {{ ref('fct_ventas') }} as v using (fecha)
where d.tramo <> 'incompleta'
group by d.semana
