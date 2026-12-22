{# Resume una tabla en unas pocas cifras que deben salir iguales en DuckDB y en Databricks:
   número de filas, una huella de las columnas exactas y la suma de cada columna decimal.
   La huella convierte cada fila en un número y los suma, así que no depende del orden. #}
{% macro huella(tabla, exactas, decimales=[]) %}
{%- set textos = [] -%}
{%- for columna in exactas -%}
    {%- do textos.append("coalesce(cast(" ~ columna ~ " as " ~ dbt.type_string() ~ "), '')") -%}
{%- endfor -%}
select '{{ tabla }}' as tabla, 'filas' as medida, cast(count(*) as double) as valor
from {{ ref(tabla) }}
union all
select '{{ tabla }}', 'huella', cast(sum({{ huella_texto(textos | join(" || '|' || ")) }}) as double)
from {{ ref(tabla) }}
{%- for columna in decimales %}
union all
select '{{ tabla }}', '{{ columna }}', cast(sum({{ columna }}) as double)
from {{ ref(tabla) }}
{%- endfor %}
{%- endmacro %}
