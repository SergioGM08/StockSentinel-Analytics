select * exclude (motivo)
from {{ ref('int_lineas_clasificadas') }}
where motivo = 'cancelación' and cantidad < 0
