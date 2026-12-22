select * {{ menos(['motivo']) }}
from {{ ref('int_lineas_corregidas') }}
where motivo = 'cancelación' and cantidad < 0
