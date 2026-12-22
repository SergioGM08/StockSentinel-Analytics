-- Cada línea del original está en ventas o en exclusiones, una sola vez y sin cambios.
with destino as (
    select linea_id, cantidad_original, importe from {{ ref('fct_ventas') }}
    union all
    select linea_id, cantidad_original, importe from {{ ref('exclusiones') }}
)

select o.linea_id, count(d.linea_id) as apariciones
from {{ ref('stg_ventas_originales') }} as o
left join destino as d
    on d.linea_id = o.linea_id and d.cantidad_original = o.cantidad and d.importe = o.importe
group by o.linea_id
having count(d.linea_id) <> 1
