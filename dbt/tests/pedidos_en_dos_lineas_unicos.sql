-- Cada línea se une como mucho a otra: ni un importe a dos cantidades, ni al revés.
select linea_importe as linea_id from {{ ref('int_pedidos_en_dos_lineas') }}
group by linea_importe having count(*) > 1
union all
select linea_unidades from {{ ref('int_pedidos_en_dos_lineas') }}
where linea_unidades is not null
group by linea_unidades having count(*) > 1
