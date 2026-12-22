-- Tabla de hechos: una fila por línea de demanda.
-- cantidad_original solo cambia en los pedidos apuntados en dos líneas (D-14).
select
    linea_id,
    factura,
    codigo_producto,
    fecha,
    pais,
    cantidad,
    precio,
    importe,
    cantidad_original
from {{ ref('int_lineas_con_motivo') }}
where motivo is null
