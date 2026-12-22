-- D-5: productos con líneas grandes en varios meses distintos antes de la prueba.
select v.codigo_producto, count(distinct date_trunc('month', v.fecha)) as meses_con_grandes
from {{ ref('int_ventas_con_anulacion') }} as v
where
    v.motivo is null
    and v.cantidad >= {{ var('tope_unidades') }}
    and v.fecha < '{{ var("inicio_prueba") }}'
group by v.codigo_producto
having count(distinct date_trunc('month', v.fecha)) >= {{ var('meses_habitual') }}
