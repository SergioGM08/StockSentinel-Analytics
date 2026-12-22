select
    pais,
    pais = 'United Kingdom' as es_reino_unido,
    pais not in ('Unspecified', 'European Community') as es_pais_concreto
from (select distinct pais from {{ ref('fct_ventas') }})
