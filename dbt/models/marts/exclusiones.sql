-- Una fila por línea del original que no es demanda, con su motivo.
select
    linea_id, motivo, factura, codigo_producto, descripcion, fecha_hora, pais, cantidad, precio,
    importe, cantidad_original
from {{ ref('int_lineas_con_motivo') }}
where motivo is not null
