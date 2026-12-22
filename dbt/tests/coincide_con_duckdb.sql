-- Fuera de DuckDB, cada cifra de control debe ser la que dio DuckDB con los datos completos.
{{ config(enabled=target.type != 'duckdb') }}
select
    coalesce(r.tabla, e.tabla) as tabla,
    coalesce(r.medida, e.medida) as medida,
    r.valor as obtenido,
    e.valor as esperado
from {{ ref('huella_resultados') }} as r
full outer join {{ ref('huella_duckdb') }} as e on e.tabla = r.tabla and e.medida = r.medida
where r.valor is null
    or e.valor is null
    or (r.medida in ('filas', 'huella') and r.valor <> e.valor)
    or (r.medida not in ('filas', 'huella') and abs(r.valor - e.valor) > 0.01)
