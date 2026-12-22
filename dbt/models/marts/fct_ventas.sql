-- Tabla de hechos: una fila por línea de demanda.
select
    linea_id,
    factura,
    codigo_producto,
    fecha,
    pais,
    cantidad,
    precio,
    importe
from {{ ref('int_lineas_con_motivo') }}
where motivo is null
