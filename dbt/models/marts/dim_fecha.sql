-- Un día por fila, incluidos los días sin ventas.
with dias as (
    select cast(dia as date) as fecha
    from generate_series(
        timestamp '{{ var("primera_semana") }}',
        timestamp '{{ var("fin_calendario") }}' - interval 1 day,
        interval 1 day
    ) as serie(dia)
)

select
    fecha,
    cast(date_trunc('week', fecha) as date) as semana,
    cast(date_trunc('month', fecha) as date) as mes,
    year(fecha) as anio,
    isodow(fecha) as dia_semana,
    case
        when fecha < '{{ var("inicio_entrenamiento") }}' then 'historia'
        when fecha < '{{ var("inicio_prueba") }}' then 'entrenamiento'
        when fecha < '{{ var("fin_prueba") }}' then 'prueba'
        else 'incompleta'
    end as tramo
from dias
