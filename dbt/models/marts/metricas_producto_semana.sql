-- Ventas de cada producto en cada semana abierta, con 0 cuando no vendió.
-- Las medias solo miran semanas anteriores, así que sirven para decidir al empezar la semana.
with ventas as (
    select
        v.codigo_producto,
        d.semana,
        sum(v.cantidad) as unidades,
        sum(v.importe) as importe,
        count(distinct v.factura) as facturas
    from {{ ref('fct_ventas') }} as v
    inner join {{ ref('dim_fecha') }} as d using (fecha)
    where d.tramo <> 'incompleta'
    group by v.codigo_producto, d.semana
),

primeras as (
    select codigo_producto, min(semana) as primera_semana
    from ventas
    group by codigo_producto
),

completas as (
    select
        p.codigo_producto,
        t.semana,
        t.tramo,
        coalesce(v.unidades, 0) as unidades,
        coalesce(v.importe, 0) as importe,
        coalesce(v.facturas, 0) as facturas
    from primeras as p
    inner join {{ ref('metricas_tienda_semana') }} as t
        on t.abierta and t.semana >= p.primera_semana
    left join ventas as v on v.codigo_producto = p.codigo_producto and v.semana = t.semana
)

select
    c.*,
    case when count(*) over previas = {{ var('semanas_media') }}
        then avg(c.unidades) over previas
    end as venta_media_previa,
    a.unidades as unidades_anio_anterior
from completas as c
left join completas as a
    on a.codigo_producto = c.codigo_producto
    and a.semana = c.semana - {{ 7 * var('semanas_anio') }}
window previas as (
    partition by c.codigo_producto order by c.semana
    rows between {{ var('semanas_media') }} preceding and 1 preceding
)
