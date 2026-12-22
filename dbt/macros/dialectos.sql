{# Lo que DuckDB y Databricks escriben de otra forma. dbt elige la versión `spark__` en Databricks,
   porque su SQL viene de Spark. #}

{# Todas las columnas menos algunas: select * {{ menos(['motivo']) }} #}
{% macro menos(columnas) %}{{ return(adapter.dispatch('menos')(columnas)) }}{% endmacro %}

{% macro default__menos(columnas) %}exclude ({{ columnas | join(', ') }}){% endmacro %}

{% macro spark__menos(columnas) %}except ({{ columnas | join(', ') }}){% endmacro %}


{# Une en un solo texto los valores de un grupo, en el orden indicado. #}
{% macro unir_textos(valor, separador, orden) %}
    {{- return(adapter.dispatch('unir_textos')(valor, separador, orden)) -}}
{% endmacro %}

{% macro default__unir_textos(valor, separador, orden) -%}
    string_agg({{ valor }}, '{{ separador }}' order by {{ orden }})
{%- endmacro %}

{% macro spark__unir_textos(valor, separador, orden) -%}
    listagg({{ valor }}, '{{ separador }}') within group (order by {{ orden }})
{%- endmacro %}


{# Cambia varios espacios seguidos por uno solo. #}
{% macro espacios_simples(columna) %}
    {{- return(adapter.dispatch('espacios_simples')(columna)) -}}
{% endmacro %}

{% macro default__espacios_simples(columna) %}regexp_replace({{ columna }}, '\s+', ' ', 'g'){% endmacro %}

{% macro spark__espacios_simples(columna) %}regexp_replace({{ columna }}, r'\s+', ' '){% endmacro %}


{# Número entero que resume un texto. Si el texto cambia, cambia el número. #}
{% macro huella_texto(texto) %}{{ return(adapter.dispatch('huella_texto')(texto)) }}{% endmacro %}

{% macro default__huella_texto(texto) %}cast('0x' || substr(md5({{ texto }}), 1, 8) as bigint){% endmacro %}

{% macro spark__huella_texto(texto) %}cast(conv(substr(md5({{ texto }}), 1, 8), 16, 10) as bigint){% endmacro %}
