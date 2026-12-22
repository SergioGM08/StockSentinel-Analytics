-- Toda venta tiene cantidad y precio positivos, y ningún precio imposible (D-14).
select v.*
from {{ ref('fct_ventas') }} as v
inner join {{ ref('int_precio_habitual') }} as p using (codigo_producto)
where v.cantidad <= 0
    or v.precio <= 0
    or v.precio >= {{ var('veces_precio_imposible') }} * p.precio_habitual
