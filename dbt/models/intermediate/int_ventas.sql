-- Líneas de venta de producto, antes de quitar anulaciones y pedidos excepcionales.
select * {{ menos(['motivo']) }}
from {{ ref('int_lineas_corregidas') }}
where motivo is null
