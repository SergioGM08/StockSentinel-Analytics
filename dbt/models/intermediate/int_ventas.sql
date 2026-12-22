-- Líneas de venta de producto, antes de quitar anulaciones y pedidos excepcionales.
select * exclude (motivo)
from {{ ref('int_lineas_clasificadas') }}
where motivo is null
