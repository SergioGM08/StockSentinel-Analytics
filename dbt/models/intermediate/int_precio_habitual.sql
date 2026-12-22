-- D-14: precio habitual de cada producto, la mediana de sus líneas de venta.
select codigo_producto, median(precio) as precio_habitual
from {{ ref('int_ventas') }}
group by codigo_producto
