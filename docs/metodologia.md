# Metodología

## 1.1 Datos y viabilidad

### Datos usados

Online Retail II (UCI): ventas de una tienda online británica del 1-12-2009 al 9-12-2011. `Customer ID` se elimina en la carga, antes de guardar nada.

| Paso | Líneas |
| --- | --- |
| Archivo original | 1.067.371 |
| Repetidas entre las dos hojas (1 al 9-12-2010) | −22.523 |
| Copias exactas | −11.812 |
| Códigos que no son producto | −5.980 |
| Cancelaciones | −17.914 |
| Otras que no son venta (cantidad o precio no positivos) | −5.928 |
| **Líneas de venta** | **1.003.214** |
| Ventas anuladas por una cancelación | −5.114 |
| Líneas de 500 unidades o más | −936 |
| **Demanda** | **997.164** (9.677.205 unidades) |

### Cancelaciones

Una venta se trata como error, y se quita, si cumple una de estas condiciones:

| Condición | Líneas | Unidades |
| --- | --- | --- |
| Se canceló la factura entera, con al menos dos líneas y en cualquier fecha | 1.954 | 70.803 |
| Se canceló la misma cantidad en un día o menos | 2.416 | 180.166 |
| Se canceló más tarde y la cantidad es al menos una semana normal | 744 | 130.521 |

La semana normal del producto $i$ es la mediana de sus unidades $y_{i,t}$ en las semanas $t$ con venta, medida antes del periodo de prueba:

$$m_i = \operatorname{mediana}\{\,y_{i,t} : y_{i,t} > 0,\ t < t_{\text{prueba}}\,\}$$

El resto de cancelaciones se considera devolución, y la venta sigue contando como demanda.

### Venta regular

Sea $f_i$ la primera semana con venta del producto y $T$ la última anterior a la prueba. El producto es regular si

$$\frac{\#\{t \in [f_i, T] : y_{i,t} > 0\}}{T - f_i + 1} \ge 0{,}75 \quad\text{y}\quad T - f_i + 1 \ge 53$$

**Resultado: 981 productos**, que suman el 45,9 % del importe vendido en el periodo de prueba.

### Periodo de prueba

| Tramo | Fechas | Semanas |
| --- | --- | --- |
| Solo historia | 30-11-2009 a 28-11-2010 | 52 |
| Entrenamiento | 29-11-2010 a 11-9-2011 | 41 |
| Prueba | 12-9-2011 a 4-12-2011 | 12 |

El corte es por fechas, nunca al azar. Los ajustes del modelo se elegirán con validación de origen móvil dentro del entrenamiento, y la prueba se usará solo al final.

### Criterios propios y supuestos

Los datos no indican el motivo de una cancelación ni si un pedido grande volverá a ocurrir. Estas reglas son elecciones del proyecto, no hechos que vengan en los datos.

| Criterio propio | Supuesto que hay detrás | Qué pasa si es falso |
| --- | --- | --- |
| Una cancelación en un día o menos es un error | Nadie recibe y devuelve un pedido tan rápido | Se pierde demanda real de clientes que se arrepintieron |
| Una factura cancelada entera no es demanda | Es un error o un pedido anulado, no una devolución | Se pierde demanda que la tienda sí tuvo que servir |
| Una cancelación tardía de al menos una semana normal es una corrección | Una devolución corriente es pequeña frente a la venta habitual | Se subestima la demanda de productos con devoluciones grandes |
| Las demás cancelaciones son devoluciones | El producto salió del almacén y luego volvió | Se cuenta como demanda algún error pequeño |
| Dos líneas idénticas son una copia | Una misma compra se registró dos veces | Se pierde hasta un 0,3 % de las unidades |
| Una línea de 500 o más es excepcional (en revisión) | No se puede prever con dos años de datos | Se subestiman los productos con pedidos grandes habituales |

### Limitaciones

- **Prueba en campaña:** cae en los meses de más ventas y no representa un año entero.
- **Emparejar sin cliente:** ventas y cancelaciones se unen por producto, cantidad, país y precio. Alguna pareja puede ser casual.
- **Cancelaciones posteriores:** la limpieza usa información que se conoció después de la venta. Es válida para reconstruir la demanda histórica, pero no estaría disponible al decidir un pedido real.
- **Copias exactas:** el 71 % son de 1 unidad, frente al 27 % en el resto. Algunas podrían ser ventas reales registradas una a una. Suman un 0,3 % de las unidades.
- **Pedidos grandes (en revisión):** el 27 % de las líneas de 500 o más se repite un año después con ese producto, en un margen de cuatro semanas. Con otras separaciones, de 3 a 10 meses, sale entre el 23 % y el 26 %, así que no parece un pico anual. La repetición se concentra en productos con pedidos grandes habituales.
- **Códigos descartados:** el filtro deja fuera algunos productos reales `DCGS`, con muy pocas ventas. Se revisa en la 1.2.

## Registro de decisiones

| D-n | Decisión | Criterio |
| --- | --- | --- |
| D-1 | Contar una sola vez el tramo que repiten las dos hojas | Las 22.523 líneas son idénticas en ambas |
| D-2 | Quitar copias exactas y conservar una línea | Mismos valores en todas las columnas. Decidido por Sergio |
| D-3 | Usar solo códigos de cinco cifras con letras opcionales | Excluye portes, ajustes, vales y pruebas |
| D-4 | Anular ventas canceladas en un día, por factura entera o por cantidad de al menos una semana normal | Las anulaciones grandes parecen correcciones, no devoluciones. Decidido por Sergio |
| D-5 | Excluir líneas de 500 unidades o más | Pedidos excepcionales. En revisión por la repetición observada en algunos productos |
| D-6 | Venta regular: ventas en al menos el 75 % de las semanas desde la primera venta | Fijado antes de ver los datos. Decidido por Sergio |
| D-7 | Exigir 53 semanas de historia antes de la prueba | El modelo usa la misma semana del año anterior. Propuesto por Claude |
| D-8 | Prueba de 12 semanas, del 12-9-2011 al 4-12-2011 | Reparto 77/23 por fechas. Sergio pidió seguir el estándar; las fechas las fijó Claude |
| D-9 | Excluir la semana del 5-12-2011 | Está incompleta: los datos acaban el viernes 9 |
