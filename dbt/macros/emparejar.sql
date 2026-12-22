{# Une cada cancelación con la venta anterior más reciente que siga libre, dentro de cada clave.
   `origen` necesita las columnas es_venta y fecha_hora. Define la CTE `parejas`.

   nivel = ventas abiertas en ese momento. Una cancelación sin venta abierta no baja de cero,
   y por eso se resta el mínimo acumulado. Una venta que sube al nivel k se empareja con la
   siguiente cancelación que sale del nivel k. #}
{% macro emparejar(origen, clave, id) -%}
{%- set claves = clave | join(', ') -%}
eventos as (
    select
        *,
        row_number() over (
            partition by {{ claves }} order by fecha_hora, es_venta desc, {{ id }}
        ) as orden
    from {{ origen }}
),

saldos as (
    select
        *,
        sum(case when es_venta then 1 else -1 end) over (
            partition by {{ claves }} order by orden
            rows between unbounded preceding and current row
        ) as saldo
    from eventos
),

niveles as (
    select
        *,
        saldo - least(0, min(saldo) over (
            partition by {{ claves }} order by orden
            rows between unbounded preceding and current row
        )) + case when es_venta then 0 else 1 end as nivel
    from saldos
),

siguientes as (
    select
        *,
        lead({{ id }}) over ventana as id_siguiente,
        lead(es_venta) over ventana as siguiente_es_venta,
        lead(fecha_hora) over ventana as fecha_siguiente
    from niveles
    window ventana as (partition by {{ claves }}, nivel order by orden)
),

parejas as (
    select
        {{ claves }},
        {{ id }} as id_venta,
        id_siguiente as id_cancelacion,
        fecha_hora as fecha_venta,
        fecha_siguiente as fecha_cancelacion
    from siguientes
    where es_venta and not siguiente_es_venta
)
{%- endmacro %}
