-- Primer motivo por el que una línea no es una venta de producto (D-1, D-2, D-3, D-11 y D-12).
-- El orden importa: cada línea recibe solo el primer motivo que cumple.
with solape as (
    select
        *,
        hoja = min(hoja) over () and fecha_hora >= '{{ var("inicio_solape") }}' as es_solape
    from {{ ref('stg_ventas_originales') }}
),

copias as (
    select
        *,
        row_number() over (
            partition by
                es_solape, factura, codigo_original, descripcion_original,
                cantidad, fecha_hora, precio, pais
            order by linea_id
        ) as numero_copia
    from solape
)

select
    linea_id, factura, codigo_producto, descripcion, cantidad, fecha_hora, fecha,
    semana, precio, importe, pais,
    case
        when es_solape then 'repetida entre hojas'
        when numero_copia > 1 then 'copia exacta'
        when codigo_producto like 'DCGS%' then 'código DCGS'
        when regexp_extract(codigo_producto, '^[0-9]{5}[A-Z]*$', 0) <> codigo_producto
            then 'código que no es producto'
        when factura like 'C%' then 'cancelación'
        when codigo_producto = '22502' and descripcion like '%60 PIECES%'
            then 'otro producto con el mismo código'
        when cantidad <= 0 or precio <= 0 then 'cantidad o precio no positivos'
    end as motivo
from copias
