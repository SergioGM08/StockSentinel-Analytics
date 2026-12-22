-- D-4: ventas cuya factura se canceló entera (mismo país y mismas líneas, al menos dos).
-- Cada cancelación se une a la venta anterior más reciente que siga libre. Funciona como
-- los paréntesis: una venta abre, una cancelación cierra y se emparejan las del mismo nivel.
with lineas as (
    select factura, pais, codigo_producto, cantidad, precio, fecha_hora, true as es_venta
    from {{ ref('int_ventas') }}
    union all
    select factura, pais, codigo_producto, -cantidad, precio, fecha_hora, false
    from {{ ref('int_cancelaciones') }}
),

facturas as (
    select
        factura,
        es_venta,
        min(fecha_hora) as fecha_hora,
        pais || '#' || {{ unir_textos(
            "codigo_producto || ';' || cantidad || ';' || precio", '|',
            'codigo_producto, cantidad, precio'
        ) }} as contenido
    from lineas
    group by factura, es_venta, pais
    having not es_venta or count(*) >= 2
),

{{ emparejar('facturas', ['contenido'], 'factura') }}

select id_venta as factura_venta, id_cancelacion as factura_cancelacion
from parejas
