-- Cifras de control de cada tabla final. Sirven para comparar lo que da cada motor.
{{ huella(
    'int_lineas_con_motivo',
    ['linea_id', 'motivo', 'factura', 'codigo_producto', 'descripcion', 'cantidad', 'fecha', 'pais'],
    ['precio', 'importe']
) }}
union all
{{ huella(
    'fct_ventas',
    ['linea_id', 'factura', 'codigo_producto', 'fecha', 'pais', 'cantidad', 'cantidad_original'],
    ['precio', 'importe']
) }}
union all
{{ huella(
    'dim_producto',
    ['codigo_producto', 'nombre', 'primera_venta', 'ultima_venta', 'semanas_historia',
     'semanas_con_venta', 'es_regular']
) }}
union all
{{ huella('dim_fecha', ['fecha', 'semana', 'mes', 'anio', 'dia_semana', 'tramo']) }}
union all
{{ huella('dim_pais', ['pais', 'es_reino_unido', 'es_pais_concreto']) }}
union all
{{ huella(
    'metricas_tienda_semana',
    ['semana', 'tramo', 'abierta', 'unidades', 'facturas', 'productos_vendidos'],
    ['importe', 'importe_por_factura']
) }}
union all
{{ huella(
    'metricas_producto_semana',
    ['codigo_producto', 'semana', 'tramo', 'unidades', 'facturas', 'unidades_anio_anterior'],
    ['importe', 'venta_media_previa']
) }}
union all
{{ huella(
    'metricas_producto',
    ['codigo_producto', 'unidades', 'clase_abc', 'es_regular'],
    ['importe', 'precio_medio', 'proporcion_semanas_con_venta', 'venta_media', 'variabilidad']
) }}
