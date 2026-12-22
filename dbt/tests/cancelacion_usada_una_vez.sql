-- Una cancelación no puede anular dos ventas, ni una venta tener dos cancelaciones.
with lineas as (
    select linea_venta, linea_cancelacion from {{ ref('int_lineas_emparejadas') }}
)

select 'venta' as lado, cast(linea_venta as {{ dbt.type_string() }}) as id from lineas group by 2 having count(*) > 1
union all
select 'cancelación', cast(linea_cancelacion as {{ dbt.type_string() }}) from lineas group by 2 having count(*) > 1
union all
select 'factura venta', factura_venta
from {{ ref('int_facturas_anuladas') }} group by 2 having count(*) > 1
union all
select 'factura cancelación', factura_cancelacion
from {{ ref('int_facturas_anuladas') }} group by 2 having count(*) > 1
