-- Un día por fila, incluidos los días sin ventas.
with dias as (
    select
        cast(date_day as date) as fecha,
        cast(date_trunc('week', date_day) as date) as semana
    from (
        {{ dbt.date_spine(
            'day',
            "date '" ~ var('primera_semana') ~ "'",
            "date '" ~ var('fin_calendario') ~ "'"
        ) }}
    ) as calendario
)

select
    fecha,
    semana,
    cast(date_trunc('month', fecha) as date) as mes,
    year(fecha) as anio,
    {{ dbt.datediff('semana', 'fecha', 'day') }} + 1 as dia_semana,
    case
        when fecha < '{{ var("inicio_entrenamiento") }}' then 'historia'
        when fecha < '{{ var("inicio_prueba") }}' then 'entrenamiento'
        when fecha < '{{ var("fin_prueba") }}' then 'prueba'
        else 'incompleta'
    end as tramo
from dias
