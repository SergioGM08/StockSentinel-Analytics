-- Resumen de cada producto en las 52 semanas anteriores a la prueba.
with anio as (
    select
        *,
        row_number() over (partition by codigo_producto order by semana desc) as semanas_atras
    from {{ ref('metricas_producto_semana') }}
    where semana < date '{{ var("inicio_prueba") }}'
        and semana >= date '{{ var("inicio_prueba") }}' - {{ 7 * var('semanas_anio') }}
),

resumen as (
    select
        codigo_producto,
        sum(unidades) as unidades,
        sum(importe) as importe,
        sum(importe) / nullif(sum(unidades), 0) as precio_medio,
        avg(cast(unidades > 0 as integer)) as proporcion_semanas_con_venta,
        case when count(*) >= {{ var('semanas_media') }}
            then avg(unidades) filter (where semanas_atras <= {{ var('semanas_media') }})
        end as venta_media,
        stddev_samp(unidades) / nullif(avg(unidades), 0) as variabilidad
    from anio
    group by codigo_producto
    having sum(unidades) > 0
),

-- Parte del importe que acumulan los productos que venden más que este.
acumulado as (
    select
        *,
        coalesce(
            sum(importe) over (
                order by importe desc, codigo_producto
                rows between unbounded preceding and 1 preceding
            ), 0
        ) / sum(importe) over () as acumulado_anterior
    from resumen
)

select
    a.* {{ menos(['acumulado_anterior']) }},
    case
        when acumulado_anterior < {{ var('corte_a') }} then 'A'
        when acumulado_anterior < {{ var('corte_b') }} then 'B'
        else 'C'
    end as clase_abc,
    p.es_regular
from acumulado as a
inner join {{ ref('dim_producto') }} as p using (codigo_producto)
