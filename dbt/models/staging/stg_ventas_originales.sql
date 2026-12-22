-- Nombres y formatos comunes. No se quita ninguna línea.
select
    file_row_number as linea_id,
    hoja,
    "Invoice" as factura,
    "StockCode" as codigo_original,
    upper(trim("StockCode")) as codigo_producto,
    "Description" as descripcion_original,
    trim(regexp_replace("Description", '\s+', ' ', 'g')) as descripcion,
    "Quantity" as cantidad,
    "InvoiceDate" as fecha_hora,
    cast("InvoiceDate" as date) as fecha,
    cast(date_trunc('week', "InvoiceDate") as date) as semana,
    "Price" as precio,
    "Quantity" * "Price" as importe,
    "Country" as pais
from {{ source('uci', 'ventas_originales') }}
