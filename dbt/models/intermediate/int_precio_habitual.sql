-- Precio habitual de cada producto: la mediana de sus líneas de venta, antes de corregir nada.
select codigo_producto, median(precio) as precio_habitual
from {{ ref('int_lineas_clasificadas') }}
where motivo is null
group by codigo_producto
