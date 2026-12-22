-- Las métricas semanales suman lo mismo que las ventas de las semanas completas.
with totales as (
    select 'ventas' as origen, sum(v.cantidad) as unidades, sum(v.importe) as importe
    from {{ ref('fct_ventas') }} as v
    inner join {{ ref('dim_fecha') }} as d using (fecha)
    where d.tramo <> 'incompleta'
    union all
    select 'tienda', sum(unidades), sum(importe) from {{ ref('metricas_tienda_semana') }}
    union all
    select 'producto', sum(unidades), sum(importe) from {{ ref('metricas_producto_semana') }}
)

select t.*
from totales as t
inner join totales as v on v.origen = 'ventas'
where t.unidades <> v.unidades or abs(t.importe - v.importe) > 0.01
