-- Del original a la demanda: líneas, unidades e importe de cada motivo, tal como se registraron.
select
    coalesce(motivo, 'demanda') as destino,
    count(*) as lineas,
    sum(cantidad_original) as unidades,
    round(sum(importe), 2) as importe
from {{ ref('int_lineas_con_motivo') }}
group by 1
order by lineas desc
