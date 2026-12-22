-- Un producto por código, con su nombre y si tiene venta regular (D-6 y D-7).
-- La regularidad se mide solo con semanas anteriores a la prueba.
with previas as (
    select
        codigo_producto,
        count(distinct date_trunc('week', fecha)) as semanas_con_venta,
        {{ dbt.datediff(
            "min(cast(date_trunc('week', fecha) as date))",
            "date '" ~ var('inicio_prueba') ~ "'",
            'week'
        ) }} as semanas_historia
    from {{ ref('fct_ventas') }}
    where fecha < '{{ var("inicio_prueba") }}'
    group by codigo_producto
),

productos as (
    select codigo_producto, min(fecha) as primera_venta, max(fecha) as ultima_venta
    from {{ ref('fct_ventas') }}
    group by codigo_producto
)

select
    p.codigo_producto,
    n.nombre,
    p.primera_venta,
    p.ultima_venta,
    coalesce(r.semanas_historia, 0) as semanas_historia,
    coalesce(r.semanas_con_venta, 0) as semanas_con_venta,
    coalesce(
        r.semanas_historia >= {{ var('semanas_historia') }}
        and r.semanas_con_venta >= {{ var('umbral_regular') }} * r.semanas_historia,
        false
    ) as es_regular
from productos as p
left join {{ ref('int_nombres_producto') }} as n using (codigo_producto)
left join previas as r using (codigo_producto)
