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
| Otro producto con el mismo código (D-12, añadido en la 1.2) | −2 |
| Otras que no son venta (cantidad o precio no positivos) | −5.928 |
| **Líneas de venta** | **1.003.212** |
| Ventas anuladas por una cancelación | −5.114 |
| Importe de un pedido sin sus unidades (D-14, añadido en la 1.3) | −5 |
| Líneas excepcionales de 500 unidades o más | −640 |
| **Demanda** | **997.453** (9.987.837 unidades) |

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

### Pedidos grandes

Hay 936 líneas de 500 unidades o más. El 27 % se repite un año después con ese producto, en un margen de cuatro semanas. Con otras separaciones, de 3 a 10 meses, sale entre el 23 % y el 26 %. No parece un pico anual, sino productos que reciben pedidos grandes a menudo:

| Meses distintos con líneas de 500 o más, antes de la prueba | Productos | Volvieron a tenerlas en la prueba |
| --- | --- | --- |
| 1 | 262 | 5 % |
| 2 | 48 | 21 % |
| 3 | 19 | 32 % |
| 4 o 5 | 16 | 25 % |
| 6 o más | 16 | 81 % |

Se conservan las líneas grandes de los 16 productos con 6 meses o más (301 líneas, 310.309 unidades). Las otras 640 líneas (836.467 unidades) se excluyen, incluidos 5 pedidos corregidos en la 1.3 (D-14).

### Venta regular

Sea $f_i$ la primera semana con venta del producto y $T$ la última anterior a la prueba. El producto es regular si

$$\frac{\#\{t \in [f_i, T] : y_{i,t} > 0\}}{T - f_i + 1} \ge 0{,}75 \quad\text{y}\quad T - f_i + 1 \ge 53$$

**Resultado: 981 productos**, que suman el 46,3 % del importe vendido en el periodo de prueba.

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
| Una línea de 500 o más es excepcional, salvo en productos que las tienen en 6 meses distintos o más | Quien recibe pedidos grandes a menudo los seguirá recibiendo; los demás no se pueden prever | Se subestima un producto que empieza a tener pedidos grandes, o se pide de más si dejan de llegar |

### Limitaciones

- **Prueba en campaña:** cae en los meses de más ventas y no representa un año entero.
- **Emparejar sin cliente:** ventas y cancelaciones se unen por producto, cantidad, país y precio. Alguna pareja puede ser casual.
- **Cancelaciones posteriores:** la limpieza usa información que se conoció después de la venta. Es válida para reconstruir la demanda histórica, pero no estaría disponible al decidir un pedido real.
- **Copias exactas:** el 71 % son de 1 unidad, frente al 27 % en el resto. Algunas podrían ser ventas reales registradas una a una. Suman un 0,3 % de las unidades.
- **Pedidos grandes:** el corte de 6 meses se eligió viendo también el periodo de prueba, así que no está validado con datos nuevos. Los demás productos con pedidos grandes pueden quedar subestimados.
- **Códigos descartados:** el filtro deja fuera algunos productos reales `DCGS`, con muy pocas ventas. Se tratan en D-11.

## 1.2 dbt y limpieza

### Flujo

Las reglas de la 1.1 se aplican en SQL con dbt y DuckDB. Cada paso es un archivo de `dbt/models`.

| Capa | Qué hace |
| --- | --- |
| `staging` | Unifica nombres y formatos. No quita ninguna línea |
| `intermediate` | Aplica cada regla por separado y anota el motivo de exclusión |
| `marts` | Modelo en estrella, tabla de exclusiones y resumen de conciliación |

El modelo en estrella tiene una tabla de hechos, `fct_ventas`, con una fila por línea de demanda, y tres dimensiones:

| Tabla | Filas | Contenido |
| --- | --- | --- |
| `fct_ventas` | 997.453 | Factura, producto, fecha, país, cantidad, precio e importe |
| `dim_producto` | 4.697 | Código, nombre, historia y si tiene venta regular |
| `dim_fecha` | 742 | Calendario diario con semana, mes y tramo (historia, entrenamiento, prueba o incompleta) |
| `dim_pais` | 43 | País, si es Reino Unido y si es un país concreto |

La semana del 5-12-2011 (D-9) sigue en `fct_ventas` porque sus ventas son reales. `dim_fecha` la marca como `incompleta` para dejarla fuera del análisis semanal.

### Conciliación con el original

Cada línea recibe solo el primer motivo que cumple, en este orden:

| Motivo | Criterio | Líneas | Unidades | Importe (£) |
| --- | --- | --- | --- | --- |
| Repetida entre hojas | D-1 | 22.523 | 166.648 | 377.488,45 |
| Copia exacta | D-2 | 11.812 | 32.065 | 54.228,42 |
| Código DCGS | D-11 | 157 | 219 | 1.154,72 |
| Código que no es producto | D-3 | 5.823 | 10.116 | −71.887,20 |
| Cancelación | No es una venta | 17.914 | −467.739 | −716.425,97 |
| Otro producto con el mismo código | D-12 | 2 | 61 | 39.619,50 |
| Cantidad o precio no positivos | No es una venta | 5.921 | −338.686 | 0,00 |
| Unida a la línea con su importe | D-14 | 7 | 18.095 | 0,00 |
| Factura cancelada entera | D-4 | 1.954 | 70.803 | 116.594,13 |
| Cancelada en un día | D-4 | 2.416 | 180.166 | 305.501,10 |
| Cancelación tardía y grande | D-4 | 744 | 130.521 | 93.329,01 |
| Total de un pedido como precio | D-14 | 5 | 6 | 1.386,81 |
| Pedido grande excepcional | D-5 | 640 | 818.776 | 615.471,85 |
| **Demanda** | | **997.453** | **9.987.441** | **18.470.789,75** |
| **Original** | | **1.067.371** | **10.608.492** | **19.287.250,57** |

Las cantidades negativas son cancelaciones y ajustes de almacén del original. La tabla usa las unidades tal como se registraron. Al corregir los pedidos en dos líneas (D-14), la demanda pasa de 9.987.441 a 9.987.837 unidades; el importe no cambia.

### Emparejar ventas y cancelaciones en SQL

Cada cancelación se une a la venta anterior más reciente que siga libre, igual que un paréntesis de cierre con el último abierto. Para una misma clave (producto, cantidad, país y precio), con las líneas ordenadas por fecha y $x_j = 1$ si la línea es venta o $-1$ si es cancelación:

$$S_j = \sum_{k \le j} x_k, \qquad n_j = S_j - \min\Big(0, \min_{k \le j} S_k\Big)$$

$n_j$ es el número de ventas que quedan abiertas. Una venta que sube al nivel $n$ se empareja con la siguiente cancelación que baja desde ese nivel. Así basta con funciones de ventana, sin recorrer las líneas una a una. La misma macro, `dbt/macros/emparejar.sql`, sirve para líneas sueltas y para facturas enteras.

### Nombre del producto

595 códigos de los 4.707 con ventas tienen más de una descripción, sin contar el 22502 (D-12).

| Criterio | 85123A | 22197 |
| --- | --- | --- |
| Más usado en sus últimos 90 días con venta | White Hanging Heart T-Light Holder | Popcorn Holder |
| Más usado en todo el periodo | White Hanging Heart T-Light Holder | Small Popcorn Holder |
| Último registrado | Cream Hanging Heart T-Light Holder | Popcorn Holder |

Se usa el primero (D-10). «Cream» aparece en 9 líneas de los dos últimos días, frente a 5.601 con «White». «Small Popcorn Holder» dejó de usarse en septiembre de 2011. Frente al más usado en todo el periodo cambian 86 nombres.

### Códigos con más de un producto

La lectura de todas las descripciones muestra que la tienda a veces reutiliza un código:

| Código | Qué ocurre | Tratamiento |
| --- | --- | --- |
| 22502 | Cesta pequeña (5,95 £) y, en 2 líneas, cesta de 60 piezas (649,50 £) | Se excluyen las 2 líneas (D-12) |
| 85144 | Mantequera (7,25 £) hasta diciembre de 2010 y quesera (1,95 £) desde enero de 2011 | Se mantiene junto: no tiene venta regular |
| 84946 | «Tea Glass Etched» y «T-Light Glass», al mismo precio y simultáneos durante dos meses | Se trata como el mismo producto |

Una de las 2 líneas del 22502 son 60 cestas a 649,50 £ (38.970 £), anuladas a los 3 minutos con el código manual `M`. El emparejamiento por producto no puede detectar ese tipo de anulación.

Otros códigos cambian de color, estampado o tamaño dentro del mismo tipo de producto. Se cuentan como un solo producto en todo el periodo (D-13). El caso más importante es el 22191, un reloj de pared regular que pasa de verde agua a marfil en 2010.

- **Supuesto:** la tienda repone el artículo con pequeñas diferencias y conserva el código, algo habitual en un comercio pequeño. Los datos no lo confirman.
- **Qué pasa si es falso:** se mezclan las ventas de dos artículos con demanda distinta, y la previsión del nuevo parte de la historia del anterior.

En 15 líneas, dos parejas de códigos tienen los nombres cruzados: 22432 y 22433 (regaderas), y 22829 y 22832 (estante y organizador de pared). También se cuentan por código.

### Comprobaciones

- **Tests de dbt:** 23 al cerrar la 1.2. Uno verifica que cada línea del original está en ventas o en exclusiones, una sola vez y con la misma cantidad e importe.
- **Comparación con Python:** `src/comparar_dbt.py` cruza las 1.067.371 líneas, las unidades de 195.632 pares producto-semana y los 981 productos regulares. No hay diferencias.
- **Empates:** en 4 casos hay dos ventas idénticas en el mismo minuto, en facturas distintas, y solo se canceló una. SQL y Python quitan la última línea registrada.

### Limitaciones

- **Códigos poco claros:** además de `DCGS`, quedan fuera como «código que no es producto» `SP1002` (una pizarra infantil) y `PADS` (rellenos de cojín a 0,001 £). Suman 19 líneas de venta.
- **Anulaciones manuales:** una venta anulada con el código `M` no se empareja con su cancelación. Solo se ha corregido el caso del 22502.
- **Precios anómalos:** se revisan en la [minifase 1.3](#precios-anómalos).
- **Nombres repetidos:** algunos códigos distintos comparten nombre, como 10133 y 10134. El código es el identificador, no el nombre.
- **Sin coste de compra:** los datos solo traen precio de venta.

## 1.3 Métricas y calidad

### Qué cifras se definen

Ocho de las diez preguntas del plan necesitan stock o coste, y las otras dos, la previsión. Todo eso llega en la 1.4. Aquí se definen las cifras de ventas en las que se apoyan:

| Tabla | Una fila por | Filas | Para qué |
| --- | --- | --- | --- |
| `metricas_tienda_semana` | Semana | 105 | Evolución de la tienda |
| `metricas_producto_semana` | Producto y semana | 407.076 | Ventas, media previa y año anterior. Base de la previsión y del pedido |
| `metricas_producto` | Producto | 3.810 | Peso en las ventas, precio medio y regularidad |

### Definiciones

Sea $y_{i,t}$ las unidades del producto $i$ en la semana $t$, y $A$ el conjunto de semanas en que la tienda vendió algo.

| Métrica | Definición |
| --- | --- |
| Importe | Suma de cantidad × precio, en libras |
| Importe por factura | Importe entre número de facturas con demanda |
| Precio medio | Importe entre unidades |
| Venta media previa | Media de $y_{i,t}$ en las 6 semanas de $A$ anteriores, sin la actual |
| Unidades del año anterior | $y_{i,t-52}$ |
| Proporción de semanas con venta | Semanas de $A$ con $y_{i,t} > 0$ entre semanas de $A$ desde la primera venta |
| Variabilidad | Desviación típica muestral de $y_{i,t}$ entre su media |
| Clase ABC | A: productos que suman el primer 80 % del importe. B: hasta el 95 %. C: el resto |

- **Semanas sin ventas:** un producto que no vende en una semana abierta cuenta como 0. Son 213.729 de las 407.076 filas.
- **Sin mirar al futuro:** la venta media de una semana solo usa semanas anteriores. `metricas_producto` resume las 52 semanas previas a la prueba y no usa ningún dato de ella.
- **Historia corta:** si un producto tiene menos de 6 semanas previas, la media queda vacía.

### Semanas de cierre

La tienda no registra ninguna venta en las semanas del 28-12-2009 y del 27-12-2010. Se tratan como cierre por Navidad y no entran en las medias (D-15). D-6 y D-7 no cambian: siguen midiendo sobre todas las semanas.

### Cuántas semanas promediar

Se compara la media de las $n$ semanas anteriores con la venta real, en los productos regulares y solo con las 40 semanas abiertas de entrenamiento (38.657 casos). El error es

$$\text{WAPE} = \frac{\sum |y_{i,t} - \hat y_{i,t}|}{\sum y_{i,t}}$$

| Semanas | Error total | Primera mitad | Segunda mitad |
| --- | --- | --- | --- |
| 4 | 73,2 % | 76,5 % | 69,9 % |
| **6** | **72,6 %** | 77,3 % | 67,8 % |
| 8 | 73,2 % | 79,1 % | 67,3 % |
| 12 | 75,1 % | 83,5 % | 66,7 % |
| 26 | 79,5 % | 88,9 % | 70,1 % |

Se usan 6 semanas (D-16). La ventaja sobre 4 u 8 es pequeña, y la mejor cambia entre mitades: 4 semanas en la primera y 12 en la segunda. El error es alto con todas, así que esta media describe las ventas recientes, pero no basta como previsión. La tabla completa sale de `src/elegir_ventana.py`.

Parte del error es ruido de las ventas semanales, no de la ventana elegida:

| Referencia | Error |
| --- | --- |
| Media de 6 semanas, cada producto y semana | 72,6 % |
| La mejor cifra fija por producto, elegida conociendo ya las ventas | 61,4 % |
| Media de 6 semanas para el total de las 4 semanas siguientes | 55,0 % |
| Media de 6 semanas para la suma de los 981 productos | 21,1 % |

El 72,6 % es alto. Es la referencia que el modelo de la [1.4](#14-previsión-y-pedido) tiene que mejorar.

### Partir de las ventas del año anterior

La alternativa natural es tomar la misma época del año anterior y ajustarla con la dinámica reciente: si en las 6 últimas semanas se vende un 20 % más que en las mismas del año pasado, se sube un 20 %.

$$\hat y_{i,t} = \tilde y_{i,t-52} \cdot \min\!\left(2, \max\!\left(\tfrac12, \frac{\bar y_{i,t}}{\bar y_{i,t-52}}\right)\right)$$

donde $\bar y_{i,t}$ es la media de las 6 semanas abiertas anteriores a $t$, y $\tilde y_{i,t-52}$, la venta del año anterior: la de la misma semana o la media de las 5 semanas de su alrededor.

| Regla | Error |
| --- | --- |
| **Media de las 6 últimas semanas** | **67,8 %** |
| Misma semana del año anterior | 103,7 % |
| Misma semana × dinámica | 95,5 % |
| 5 semanas del año anterior × dinámica | 77,2 % |
| Mitad media de 6, mitad la regla anterior | 69,8 % |

Se mide en 28.083 casos de 34 semanas, del 17-1-2011 al 5-9-2011, los únicos con todos los datos necesarios. Por eso la media de 6 da 67,8 % y no 72,6 %. La tabla sale de `src/comparar_reglas.py`.

La dinámica mejora el uso del año anterior, pero no supera a la media reciente: una semana suelta de hace un año es muy ruidosa para un solo producto. **Esta comparación no incluye el otoño**, que es cuando más debería ayudar el año anterior, porque los datos no tienen un otoño previo con el que probarlo antes del periodo reservado. Por eso el año anterior y la dinámica no se descartan: entran como variables del modelo de la 1.4.

### Precios anómalos

La factura 507637 explica los precios más extremos:

| Producto | Unidades | Precio (£) |
| --- | --- | --- |
| Flag of St George Car Flag | 10.200 | 0,00 |
| Flag of St George Car Flag | 1 | 1.157,15 |

Es un pedido de 10.200 banderas por 1.157,15 £, apuntado en dos líneas: una con las unidades y otra con el importe. La regla para estos casos (D-14) es:

1. **Detectar:** la línea tiene un precio de 50 veces o más el habitual del producto. Hay 12, todas de dos banderas de San Jorge (84016 y 84033).
2. **Unir:** si la misma factura tiene otra línea del mismo producto con unidades y precio 0, las dos pasan a ser una venta. Con $u$ unidades en la línea a precio 0 e importe $I$ en la otra, la cantidad es $u$ y el precio, $I / u$. El ejemplo queda en 10.200 banderas a 0,1134 £.
3. **Excluir:** si no aparece la línea de unidades, no se sabe cuántas fueron y la línea sale de la demanda.

| Resultado | Pedidos | Importe (£) |
| --- | --- | --- |
| Unidos, menos de 500 unidades: entran en la demanda | 2 (299 y 99 unidades) | 110,63 |
| Unidos, 500 unidades o más: salen por D-5 | 5 (17.697 unidades) | 1.982,49 |
| Sin línea de unidades: se excluyen | 5 | 1.386,81 |

- **Indicio sobre los 5 excluidos:** en 3 de ellos hay ajustes de almacén del mismo producto entre 3 y 7 minutos después (−3.300, −299 y −10.200 en dos apuntes). Los tres dan el mismo precio, unos 0,085 £, así que parecen pedidos grandes del mismo tipo. No se usan para corregir, porque son apuntes con otro número de factura y la relación no es segura.
- **Efecto en la previsión:** ninguno. Ninguna de las dos banderas tiene venta regular.
- **Lo que se conserva:** 2.410 líneas tienen un precio de entre 5 y 44 veces el habitual y suman 27.286,14 £, el 0,15 % del importe. En 2.307 de ellas el mismo precio se repite en otras facturas, y 1.746 son de una sola unidad. Pueden ser otra tarifa o un paquete vendido como una unidad. Los datos no permiten distinguirlo; si son paquetes, faltan unidades en la demanda.

### Clases ABC

| Clase | Productos | Regulares | Importe | Variabilidad mediana |
| --- | --- | --- | --- | --- |
| A | 820 | 521 | 80,0 % | 1,03 |
| B | 957 | 399 | 15,0 % | 1,39 |
| C | 2.033 | 61 | 5,0 % | 2,63 |

Los cortes del 80 % y el 95 % son la convención habitual, no salen de los datos (D-17).

### Comprobaciones

- **Tests de dbt:** 39. Los nuevos comprueban que las métricas suman lo mismo que las ventas, que ningún producto se repite en una semana, que los 981 regulares tienen métricas, que no quedan cantidades ni precios imposibles y que cada pedido en dos líneas se une una sola vez.
- **Comparación con pandas:** `src/comparar_metricas.py` repite las tres tablas a partir del archivo original. Coinciden todas las filas y columnas, con una tolerancia de una millonésima.

### Limitaciones

- **Ventas, no demanda completa:** si un producto se agotó, sus ventas bajan aunque hubiera clientes. Los datos no lo indican.
- **Una clase no es una prioridad:** ABC se calcula con importe de venta, no con beneficio, porque no hay coste de compra.
- **Importe por factura:** no incluye portes, devoluciones ni pedidos excepcionales, así que no es la facturación de la tienda.

## 1.4 Previsión y pedido

### Qué se conoce cada lunes

Se prevé con las ventas hasta el domingo anterior, para dos plazos: una semana, comparable con la 1.3, y dos semanas, que es lo que cubre un pedido. Las 12 semanas de prueba se abrieron una sola vez, con el modelo y los parámetros del pedido ya guardados en el commit `7e5347e`.

### Modelo

Un único LightGBM aprende de los 981 productos a la vez. En lugar de prever unidades, prevé la venta en proporción al nivel reciente del producto:

$$e_{i,t} = \frac{\bar y^{(6)}_{i,t} + \bar y^{(13)}_{i,t}}{2} + 1, \qquad \hat y_{i,t} = h\, e_{i,t}\, f(x_{i,t})$$

donde $\bar y^{(n)}$ es la media de las $n$ semanas abiertas anteriores y $h$, el número de semanas que se prevén. Así comparten patrón un producto que vende 5 y otro que vende 500. Cada caso pesa $h\, e_{i,t}$, de modo que el modelo minimiza el error en unidades.

| Variables | Qué aportan |
| --- | --- |
| Última semana y medias de 3, 6, 13 y 26 | Nivel y dinámica reciente |
| Desviación, máximo y semanas sin venta | Lo irregular que es el producto |
| Facturas por semana | Distinguen muchos clientes pequeños de un pedido suelto |
| Ventas del año anterior y cuánto subieron entonces el producto y la tienda | Época del año |
| Semana del año, precio y nombre con «Christmas» | Contexto |

Se entrena con la pérdida cuantílica, que para el cuantil $q$ castiga $q$ por unidad de menos y $1-q$ por unidad de más. Con $q = 0{,}5$ se obtiene la previsión, y con $q = 0{,}95$, el nivel de stock. Cada previsión es la media de 5 entrenamientos que solo cambian en el azar (D-29). Se vuelve a entrenar cada 4 semanas, siempre con ventas ya conocidas.

### Elección del modelo, antes de la prueba

26 semanas de entrenamiento, del 14-3-2011 al 5-9-2011 (25.506 casos), con previsión a una semana:

| Previsión | Error (WAPE) | Sesgo |
| --- | --- | --- |
| Media de 6 semanas | 67,5 % | −0,6 % |
| Media de 6 × 0,8 | 63,6 % | −20,5 % |
| Media de 6 × subida de la tienda hace un año | 70,7 % | +6,3 % |
| Media de 6 × raíz de la subida del producto hace un año | 69,9 % | −0,1 % |
| **LightGBM** | **60,1 %** | −24,3 % |
| LightGBM sin variables del año anterior | 60,2 % | −26,5 % |
| LightGBM con el doble de árboles y de hojas | 60,2 % | −22,4 % |

- **Parte de la mejora no viene del modelo.** Multiplicar la media por 0,8 ya baja el error, porque las ventas tienen picos y el error absoluto se minimiza en la mediana, que está por debajo de la media. El modelo mejora también esa regla.
- **El año anterior aporta muy poco** en estas semanas (0,1 puntos). Se mantiene porque aquí no hay otoño, que es cuando más podría ayudar.
- **Un modelo más grande no mejora**, así que se usa el pequeño.

### Cuánto margen de mejora queda

En esas mismas 26 semanas, la mejor cifra fija por producto, elegida conociendo ya las ventas, falla un 57,6 %. El modelo, sin conocerlas, falla un 60,1 %. No es un límite teórico, pero indica que gran parte del error son saltos de una semana a otra.

También se probó en la 1.4, sin mejora, la media de tres modelos y mezclar el modelo con la regla del año anterior (63,3 % a partes iguales). El error depende mucho del volumen:

| Productos, por ventas | Mediana de unidades por semana | Error |
| --- | --- | --- |
| Tercio que menos vende | 7 | 82,1 % |
| Tercio central | 26 | 72,5 % |
| Tercio que más vende | 84 | 56,2 % |

Una mejora grande necesitaría información que estos datos no traen: promociones, visitas a la web, pedidos ya comprometidos o más años de historia. Si se prueban cambios, deben elegirse con estas 26 semanas; la prueba ya se ha abierto y no sirve para elegir.

### Examen final de la previsión

12 semanas, del 12-9-2011 al 4-12-2011:

| Plazo | Media de 6 semanas | Modelo | Semanas en que gana el modelo |
| --- | --- | --- | --- |
| **1 semana** (11.772 casos) | 57,9 % | **53,1 %** | 12 de 12 |
| 2 semanas (10.791 casos) | 49,2 % | 44,3 % | 11 de 11 |

El modelo falla un 8 % menos que la regla simple a una semana. El 72,6 % de la 1.3 se midió en otras semanas; la comparación válida es la de esta tabla, con las mismas semanas para ambos.

El modelo prevé en total un 25,5 % menos de lo vendido, por apuntar a la mediana, y la media, un 9,4 % menos. **Por eso la previsión central no sirve para pedir**, y el pedido usa el cuantil 0,95. La demanda de una semana quedó por debajo de ese cuantil en el 93,4 % de los casos, algo menos del 95 % buscado.

### Supuestos del pedido

Los datos solo traen ventas. **El stock, el plazo y los costes son simulados.**

| Supuesto | Valor | En qué se apoya |
| --- | --- | --- |
| Coste de compra | 50 % del precio de venta | Las tiendas de regalos australianas gastan en mercancía entre el 44 % y el 56 % de lo que facturan ([ATO, 2023-24](https://www.ato.gov.au/Business/Small-business-benchmarks/In-detail/Gift-stores/)). No es un dato británico ni de 2011, y esta tienda también vende a mayoristas, con lo que su coste podría ser mayor |
| Plazo de entrega | 1 semana | Mayoristas británicos con existencias: [2 o 3 días](https://widdop.co.uk/more-info/faq) y [de 1 a 7 días laborables](https://www.gainsboroughgiftware.com/site/delivery). Son plazos actuales. No vale si la tienda importa: [30 a 60 días de fabricación y 25 a 35 de barco](https://www.epicsourcing.co.uk/epic-guides/sourcing-homeware-from-china-vietnam-uk-guide-2026) |
| Objetivo de servicio | 95 % de las semanas con ventas, sin que falte nada | Elección de negocio, tomada de la versión 1 |
| Mantener stock | 25 % de su coste al año | Convención del sector: [entre el 20 % y el 30 %](https://www.netsuite.com/portal/resource/articles/inventory-management/inventory-carrying-costs.shtml), sumando capital, almacén, seguros y productos que se estropean o pasan de moda. No es un dato de esta tienda. Solo afecta al coste total |
| Venta no servida | Se pierde, y cuesta el margen | Tomado de la versión 1 |

### Política de pedido

Cada lunes llega lo pedido el lunes anterior y se pide

$$\text{pedido} = \max(0,\ S_{i,t} - \text{stock} - \text{en camino})$$

$S_{i,t}$ cubre dos semanas, hasta que llegue el pedido siguiente. Se comparan dos formas de calcularlo:

| Política | Nivel $S$ | Ajuste antes de la prueba |
| --- | --- | --- |
| Regla simple | Media de 6 semanas × 2 × (1 + colchón) | Colchón del 180 % |
| Modelo | Cuantil $q$ de la venta de dos semanas | $q = 0{,}95$ |

En ambas se toma el menor valor que llegó al 95 % de servicio en las 26 semanas de validación.

### Examen final del pedido

| | Regla simple | Modelo |
| --- | --- | --- |
| Stock medio, a precio de coste | 255.728 £ | **202.928 £ (−21 %)** |
| Semanas con ventas en las que no faltó nada | 93,7 % | **94,9 %** |
| Unidades servidas | **95,4 %** | 94,3 % |
| Coste de mantener stock y margen perdido, 12 semanas | **63.107 £** | 63.685 £ |

**El modelo libera unas 53.000 £ de stock, pero no abarata el conjunto.** Falla en menos ocasiones, y cuando falla deja sin servir más unidades, sobre todo en productos de mucha venta. El margen que pierde ahí compensa lo que ahorra en almacén.

La diferencia depende de qué se iguale:

| Condición común | Stock regla | Stock modelo | Diferencia |
| --- | --- | --- | --- |
| 95 % de semanas sin faltas | 303.087 £ | 204.051 £ | −33 % |
| 95 % de unidades servidas | 242.451 £ | 220.031 £ | −9 % |

Estas dos filas interpolan entre parámetros con las ventas de la prueba ya conocidas. Sirven para comparar, no son un resultado que se hubiera podido obtener entonces.

Ejemplo, «Lunch Bag Woodland», 19-9-2011: el modelo fija un nivel de 730 bolsas. Hay 623, así que pide 107. La regla simple fija 1.310, tiene 1.130 y pide 180. En las 12 semanas no faltó ninguna bolsa con ninguna de las dos.

### Si el pedido tarda 4 semanas

Mismo proceso, con los parámetros elegidos otra vez antes de la prueba (`src/sensibilidad_plazo.py`):

| Política | Stock medio | Semanas sin faltas | Unidades servidas | Coste, 12 semanas |
| --- | --- | --- | --- | --- |
| Regla simple (colchón del 130 %) | 446.231 £ | 91,7 % | 94,0 % | 84.794 £ |
| Modelo ($q = 0{,}925$) | 409.919 £ | 95,9 % | 94,8 % | 66.671 £ |

Con un proveedor lento hace falta el doble de stock. El modelo sigue necesitando menos (−8 %) y además falla menos.

### Comprobaciones

- **Sin mirar al futuro:** un test cambia todas las ventas posteriores a un lunes y comprueba que ni las variables ni la previsión de ese lunes se mueven.
- **Simulación:** un test la compara con un caso de tres semanas hecho a mano.

### Limitaciones

- **Un solo otoño:** el modelo no pudo ensayar esa época antes de la prueba, y 12 semanas de campaña no representan un año.
- **Picos:** ningún método anticipa un salto aislado. El 24-10-2011 se vendieron 5.328 «World War 2 Gliders» cuando el modelo preveía 703 esa semana; faltaron 3.085.
- **Arranque:** la simulación empieza con el stock objetivo de cada política, así que la primera semana no pide nada.
- **Limpieza con datos posteriores:** las ventas anuladas se quitan aunque la cancelación llegara después (1.1). En la práctica, el lunes todavía no se sabría.
- **Pedidos grandes excluidos (D-5):** el pedido no cubre los excepcionales de 500 unidades o más.
- **Ventas, no demanda:** la demanda simulada es lo que la tienda vendió de verdad. Si entonces se agotó algo, no se ve.

## 1.5 Tests automáticos

### Qué se ejecuta

Cada vez que se sube un cambio, en cualquier rama, GitHub Actions instala el proyecto en una máquina vacía y ejecuta estos pasos (`.github/workflows/tests.yml`). Si uno falla, el cambio queda marcado en rojo. Usan una muestra pequeña de los datos.

| Paso | Qué detecta |
| --- | --- |
| `dbt build` | Errores en el SQL y los 39 tests de datos |
| `comparar_dbt.py` y `comparar_metricas.py` | Que dbt deje de coincidir con el mismo cálculo en Python |
| `comprobar_muestra.py` | Que la muestra pierda algún caso de limpieza, o que la previsión no pueda leer las tablas de dbt |
| `pytest` | Errores en las variables, la previsión y la simulación del pedido |

### La muestra

El archivo completo no está en el repositorio, y descargarlo en cada cambio haría depender los tests de otra web. Se usa una muestra de 32.361 líneas (0,4 MB) con la historia completa de 37 códigos:

- **12 elegidos por sus casos:** entre todos cubren los 13 motivos de exclusión, como la cesta de 60 piezas (D-12) o las banderas apuntadas en dos líneas (D-14).
- **El resto, uno de cada 40 productos regulares**, por orden de código.

Se guardan productos completos, no líneas al azar, porque una venta suelta sin su cancelación no permitiría probar las reglas.

### Comprobación: ¿detecta errores?

Se introdujeron seis errores a propósito, uno cada vez:

| Error introducido | Qué lo detecta |
| --- | --- |
| Emparejar ventas que no tienen cancelación | Test de dbt |
| No corregir el precio de los pedidos en dos líneas | Test de dbt |
| Quitar solo a partir de la segunda copia exacta | Comparación con Python |
| Subir de 500 a 600 el tope de un pedido grande | Comparación con Python |
| Incluir la semana actual en la venta media previa | Comparación con pandas |
| Emparejar también ventas de facturas ya canceladas enteras | Comparación con Python |

El último no se detectaba con la primera versión de la muestra: en los datos completos solo cambia una línea, del producto 22109. Se añadieron ese producto y el 21955, que está en la misma factura.

### Por qué la muestra no basta

Con esos seis errores se ajustó la muestra, así que no sirven para saber cuánto se le escapa. Se probaron otros ocho, elegidos sin mirar la muestra. Uno no cambia ningún resultado con estos datos. De los otros siete:

| Datos | Errores detectados |
| --- | --- |
| Muestra | 4 de 7 |
| Datos completos | 7 de 7 |

A la muestra se le escaparon:

- no reconocer los códigos con dos letras o más, que cambia 1.210 líneas
- bajar de 50 a 40 veces el límite de precio imposible (D-14)
- subir de 6 a 7 los meses para conservar pedidos grandes (D-5)

Por eso hay una segunda ejecución, `.github/workflows/datos-completos.yml`. Se lanza solo cuando cambia algo que puede afectar a la limpieza (dbt, los scripts que la comprueban o las versiones de las librerías). Descarga los datos completos, repite dbt y las comparaciones, y comprueba que las cifras de `resultados/viabilidad.json` no cambian.

### Limitaciones

- **La segunda ejecución depende de la web de UCI.** Si no responde, saldrá en rojo sin que el código esté mal. La de la muestra no se ve afectada.
- **No se repiten la previsión ni el examen final.** El error del modelo y el stock publicados salen de ejecutar los scripts a mano; aquí solo se verifica que el código funciona.
- **Un error que cometan igual dbt y Python no se detecta** al compararlos.

## 1.6 dbt en Databricks

### Qué se ejecuta

El mismo proyecto de dbt funciona en dos motores: DuckDB, que sigue siendo la base del proyecto, y Databricks Free Edition, que se lanza a mano como demostración. Los datos se suben una vez, como tabla de Databricks, y un trabajo (*job*) lee el código de este repositorio y ejecuta `dbt build`.

| | DuckDB | Databricks |
| --- | --- | --- |
| Dónde | Ordenador propio y GitHub Actions | SQL warehouse 2X-Small, sin servidor |
| Datos | Archivo Parquet local | Tabla Delta `workspace.default.ventas_originales` |
| Cuándo | En cada cambio | A mano |

### Qué SQL cambia

La mayor parte se ha reescrito con funciones que entienden los dos motores. Lo que no tiene una forma común está en `dbt/macros/dialectos.sql`, y dbt elige la versión según el motor:

| Para qué | DuckDB | Databricks |
| --- | --- | --- |
| Todas las columnas menos una | `* exclude (motivo)` | `* except (motivo)` |
| Unir textos en orden | `string_agg(x, '\|' order by y)` | `listagg(x, '\|') within group (order by y)` |
| Dejar un solo espacio | `regexp_replace(x, '\s+', ' ', 'g')` | `regexp_replace(x, r'\s+', ' ')` |
| Convertir un texto en número de control | `'0x'` y `cast` | `conv(…, 16, 10)` |

Tras los cambios, las 22 tablas que ya existían en DuckDB tienen el mismo contenido que antes, fila a fila y con los decimales redondeados a 6 cifras.

### Cómo se comprueba que coinciden

`huella_resultados` resume siete tablas finales y la de motivos por línea en 29 cifras de control:

- **Filas** de cada tabla.
- **Huella** de las columnas exactas (códigos, fechas, cantidades, motivos). Cada fila se convierte en un número con MD5 y se suman todos: $H = \sum_i h(\text{fila}_i)$. No depende del orden, y si cambia un valor cambia la suma, salvo una coincidencia muy improbable.
- **Suma** de cada columna decimal (precios, importes, medias).

Las cifras de DuckDB se guardan en `dbt/seeds/huella_duckdb.csv`. En Databricks, el test `coincide_con_duckdb` falla si una fila o una huella no es idéntica, o si una suma se desvía más de 0,01. GitHub comprueba con los datos completos que ese archivo está al día.

### Resultado

| Ejecución | Resultado |
| --- | --- |
| Spark 4.0 local, datos completos | 65 de 65 pasos correctos, incluidas las 29 cifras |
| Spark 4.0 local, con el tope de D-5 cambiado a 600 | El test detecta la diferencia: 21 cifras distintas |
| **Databricks Free Edition, datos completos** | **Terminado sin errores en 2 min 26 s, dentro de la cuota gratuita** |

Los 65 pasos son 24 modelos, 1 archivo de cifras y 40 tests. `dbt build` termina con error si falla cualquiera, así que el resultado de Databricks incluye la comparación con DuckDB: 997.453 líneas de demanda y 981 productos regulares en ambos.

![Ejecución terminada en Databricks](img/databricks_ejecucion.png)

### Limitaciones

- **No es una prueba de rendimiento.** Un millón de líneas cabe en un ordenador, y DuckDB tarda menos de 10 segundos. Aquí Databricks demuestra que el proyecto se puede llevar a la nube, no que haga falta.
- **No se repite en cada cambio.** Un cambio de SQL que funcione en DuckDB podría fallar en Databricks hasta que se vuelva a lanzar.
- **Es SQL sobre Spark, no PySpark.** La previsión y el pedido siguen en Python, fuera de Databricks.
- **Depende de una cuenta gratuita,** que Databricks puede borrar si pasa mucho tiempo sin uso.

## 1.7 Primera publicación

### Instalar y ejecutar desde cero

Se siguieron las instrucciones del README en una carpeta vacía de Linux y en un Windows vacío de GitHub, con la descarga incluida. Todos los pasos terminan bien en los dos.

### Las mismas cifras en cada ejecución

La prueba sacó un fallo: las cifras del modelo cambiaban un poco cada vez que se repetía dbt.

| Ejecución, antes de corregirlo | Stock medio del modelo | Coste, 12 semanas |
| --- | --- | --- |
| Publicada en la 1.4 | 200.864 £ | 64.170 £ |
| Linux, desde cero | 202.987 £ | 63.663 £ |
| Windows, desde cero | 200.958 £ | 63.871 £ |

- **Causa:** DuckDB suma en paralelo, y con decimales el orden de la suma cambia la última cifra. El importe semanal variaba menos de 0,000000000003 £. A LightGBM le basta para elegir otros cortes en sus árboles, y a partir de ahí las previsiones se separan.
- **Corrección:** el importe se redondea a 6 decimales antes de entrenar (D-28).
- **Resultado:** dos construcciones seguidas en Linux, un segundo Linux y un Windows de GitHub dan las mismas cifras.
- **Consecuencia:** el stock medio publicado pasa de 200.864 £ a 202.744 £ y el coste, de 64.170 £ a 63.462 £, todavía con un solo entrenamiento.

**¿Basta un decimal tan pequeño?** Se comprobó cambiando solo eso, con el mismo ordenador, datos y código. Sin tocar nada, dos ejecuciones son idénticas. Al mover los precios al azar en la cifra decimal 15, se obtienen diferencias como las de arriba:

| Qué se cambia, 8 veces cada uno | Stock medio | Coste, 12 semanas | Pedido de «Lunch Bag Woodland», 19-9-2011 |
| --- | --- | --- | --- |
| Precio, en la cifra decimal 15 | 201.388 a 204.108 £ | 63.407 a 64.607 £ | 21 a 146 bolsas |
| La semilla, que fija el azar del entrenamiento | 201.603 a 207.364 £ | 62.867 a 64.705 £ | 66 a 142 bolsas |

El motivo es que un árbol no hace cuentas graduales con el precio, sino preguntas de sí o no. Si el precio de un producto no cambia, su precio relativo es 1; con el ruido, a veces es 0,9999999999999999 y cae al otro lado de «¿es menor que 1?». Cada árbol corrige al anterior, así que la diferencia se arrastra por los 300.

Redondear hace que las cifras se repitan, no que sean más estables: con otra semilla, el nivel de un producto cambia normalmente cerca de un 3 %, y en algunos casos mucho más.

### Media de 5 entrenamientos

Para que el pedido de un producto no dependa del azar de un entrenamiento, se hace la media de varios que solo se diferencian en la semilla (D-29). Combinar previsiones es habitual: el ganador de la competición M5 promediaba [6 modelos LightGBM por serie](https://statmodeling.stat.columbia.edu/wp-content/uploads/2021/10/M5_accuracy_competition.pdf), distintos entre sí, y un [estudio de Amazon](https://arxiv.org/html/2508.10063v1) encuentra que los conjuntos de modelos dan previsiones de demanda más estables sin empeorar apenas el acierto.

El número se eligió con las 26 semanas de validación, repartiendo 20 entrenamientos en grupos:

| Entrenamientos por grupo | Diferencia típica por producto entre dos grupos | La superan 5 de cada 100 | Error del cuantil 0,95 (pérdida por unidad vendida) |
| --- | --- | --- | --- |
| 1 | 2,7 % | 9,5 % | 0,1219 |
| 2 | 1,9 % | 6,9 % | 0,1217 |
| **5** | **1,2 %** | **4,2 %** | **0,1216** |
| 10 | 0,9 % | 3,3 % | 0,1216 |

Con 5 se reduce a menos de la mitad. Pasar a 10 mejora poco y dobla el tiempo. El acierto queda igual: la ventaja es la estabilidad.

**Qué cambia en lo publicado.** La prueba ya se había abierto, así que repetir el examen con este cambio no es una prueba nueva. No se eligió por su resultado, y las cifras apenas se mueven: el stock medio pasa de 202.744 £ a 202.928 £ (un 21 % menos que la regla) y el coste, de 63.462 £ a 63.685 £. Al repetir el ajuste con las semanas de validación, salen elegidos los mismos parámetros del pedido.

**Cuánta precisión tienen las cifras.** Se repitió el examen con 8 grupos de 5 semillas distintas:

| | Un entrenamiento, 8 veces | Media de 5, 8 veces |
| --- | --- | --- |
| Stock medio | 201.603 a 207.364 £ | 201.949 a 204.813 £ |
| Frente a la regla simple | −19 % a −21 % | −20 % a −21 % |
| Coste, 12 semanas (la regla, 63.107 £) | 62.867 a 64.705 £ | 63.184 a 63.973 £ |
| Pedido de «Lunch Bag Woodland», 19-9-2011 | 66 a 142 bolsas | 70 a 128 bolsas |

Los totales son estables. El pedido de un producto en una semana concreta todavía varía, porque es una resta entre el nivel y el stock: si el nivel de 730 cambia un 3 %, el pedido cambia en 22 bolsas.

### Limitaciones

- **Otras versiones u otros procesadores** pueden dar cifras algo distintas. Las comprobadas son las de `requirements.txt` con Python 3.13.
- **GitHub no repite la previsión en cada cambio** (véase la [1.5](#15-tests-automáticos)); esta comprobación se hizo una vez.

## 2.1 Consultas del asistente

### Qué son

Seis funciones de `app/consultas.py`. El asistente elegirá una, y ella le devuelve las cifras, la tabla que se enseña debajo de la respuesta y los avisos que debe dar. Leen los archivos de `resultados/`, sin entrenar nada ni necesitar la base de datos completa, así que la web podrá funcionar solo con este repositorio.

| Consulta | Recibe | Devuelve | Preguntas del plan |
| --- | --- | --- | --- |
| `buscar_producto` | Nombre o código | Productos que coinciden, con código y precio | Todas las de un producto |
| `ver_pedido` | Semana | Qué pedir, cuánto cuesta y qué se puede agotar antes de que llegue | 1, 2 y 5 |
| `explicar_pedido` | Producto y semana | Previsión, colchón, nivel, stock, pedido y el motivo en una frase | 3 |
| `simular_cantidad` | Producto y cantidad, o una proporción (0,5 = la mitad), también de todo el pedido | Coste, semanas que dura y probabilidad de que baste | 4 |
| `ver_prevision` | Producto, o el orden de la lista | Ventas previstas y fiabilidad | 8 y 9 |
| `resumen_tienda` | Semana | Valor del stock, lo que sobra y comparación con la regla simple | 6, 7 y 10 |

Si no se indica la semana, se usa la última de la prueba (28-11-2011).

### Datos añadidos

`src/preparar_consultas.py` calcula lo que la primera entrega no guardaba, con el mismo modelo y sin cambiar ningún ajuste:

- **Previsión a una semana**, que es lo que tarda en llegar el pedido.
- **Más cuantiles de la venta de dos semanas** (0,5, 0,65, 0,8, 0,9 y 0,95), para saber cuánto riesgo tiene pedir menos.
- **Error de cada producto** antes de la prueba, para la fiabilidad.

El script se detiene si el nivel de stock recalculado difiere en alguna de las 11.772 filas del publicado. Coinciden todas. Cada cuantil se entrena por separado y a veces uno supera al siguiente; se recorta en 17 de las 94.176 previsiones.

### Qué se agotará antes de que llegue el pedido

Hay dos avisos, según qué ventas de una semana no cubre el stock $I_{i,t}$ (D-30):

| Aviso | Condición | Qué significa |
| --- | --- | --- |
| **Urgente** | $I_{i,t} < \hat q_{0{,}5}(y_{i,t})$ | Lo más probable es que se agote |
| **En riesgo** | $\hat q_{0{,}5}(y_{i,t}) \le I_{i,t} < \hat q_{0{,}8}(y_{i,t})$ | Podría agotarse si se vende más de lo normal |

Los urgentes son la lista por defecto; los productos en riesgo se pueden añadir. Lo que ocurrió en las 12 semanas de prueba, en las que hubo 524 faltas:

| Se avisa si el stock no cubre | Avisos | Se agotó de verdad (precisión) | Faltas avisadas (recall) |
| --- | --- | --- | --- |
| **La previsión central (cuantil 0,5): urgentes** | 180, unos 16 por semana | **76 %** | 26 % |
| **El cuantil 0,8: urgentes y en riesgo** | 399, unos 36 por semana | **55 %** | 42 % |
| El cuantil 0,95 | 1.306, unos 119 por semana | 24 % | 59 % |

Las medias por semana no cuentan la primera, que empieza con el almacén lleno. No hay un criterio mejor que otro: con más avisos se escapan menos faltas y hay más falsas alarmas. El 0,95 se descarta porque 3 de cada 4 avisos sobran. De los productos sin ningún aviso se agotó el 3 %. La mayoría de las faltas son saltos de venta que ningún criterio anticipa sin llenar la lista de falsas alarmas. La tabla describe la prueba, no es una validación nueva.

### Fiabilidad por producto

Es el error de la previsión de dos semanas en los 25 lunes anteriores a la prueba, del 14-3 al 29-8-2011:

$$\text{WAPE}_i = \frac{\sum_t |y_{i,t} - \hat y_{i,t}|}{\sum_t y_{i,t}}$$

Los 981 productos se reparten en tres grupos de 327 (D-31). La separación se mantiene en la prueba, que no se usó para formarlos:

| Fiabilidad | Error antes de la prueba | Error en la prueba |
| --- | --- | --- |
| Alta | 39 % | 39 % |
| Media | 58 % | 47 % |
| Baja | 79 % | 58 % |

Es una comparación entre productos: «alta» no significa que acierte siempre. La lista de los menos fiables solo incluye lo que se pide esa semana. Sin ese filtro la encabezan productos que ya casi no se venden.

### Qué pasa si se pide otra cantidad

La función compara stock más pedido con los cuantiles de la venta de dos semanas y dice entre qué dos queda. No da un porcentaje exacto, porque solo hay cinco puntos calculados. Lo que ocurrió en la prueba está algo por debajo de lo previsto:

| Cuantil | 50 % | 65 % | 80 % | 90 % | 95 % |
| --- | --- | --- | --- | --- | --- |
| Casos en que las ventas no lo superaron | 48 % | 62 % | 77 % | 88 % | 94 % |

Ejemplo, «Lunch Bag Woodland», 19-9-2011: pedir 54 bolsas en lugar de 107 deja 677 para dos semanas, y la probabilidad de que basten baja de «95 % o más» a «entre el 90 % y el 95 %».

### Stock que sobra

Es lo que supera el nivel que busca el modelo, $\max(0, I_{i,t} - S_{i,t})$, a precio de coste (D-32). El 28-11-2011 hay 236.835 £ en el almacén y sobran 20.313 £, repartidas en 370 productos.

Esas 236.835 £ son del lunes. El stock medio publicado, 202.928 £, es menor porque cuenta lo que se vende durante la semana.

### Lo que las respuestas avisan siempre

- El stock, el plazo y el coste son simulados.
- El pedido de un producto suelto varía entre entrenamientos (1.7).
- La previsión central se queda corta en conjunto (1.4) y no sirve como cantidad que pedir.
- Tener menos stock no es un ahorro: el coste total es casi igual.

### Comprobaciones

- **Cifras de la primera entrega:** los tests llevan escritas a mano las del README: 202.928 £ y 255.728 £ de stock, 94,9 % y 93,7 % de semanas sin faltas, 63.685 £ y 63.107 £ de coste, 53 % y 58 % de error y el ejemplo de «Lunch Bag Woodland». El stock, el servicio, el coste y el error se rehacen además a partir de las tablas que leen las consultas.
- **Sin mirar al futuro:** un test cambia las ventas de una semana y todo lo posterior, y ninguna respuesta de esa semana cambia. La única excepción es la comparación con la regla simple, que resume las 12 semanas ya terminadas y lo indica.
- **Errores a propósito:** de siete cambios que alteran una respuesta, los tests detectaron cinco. Se reforzaron para los otros dos.

### Limitaciones

- **Nombres en inglés:** el buscador compara palabras, no traduce. El asistente tendrá que pasar «lunch bag», no «bolsa».
- **Solo productos con venta regular:** los demás códigos no tienen previsión ni pedido.
- **Un precio por producto:** el coste usa el precio medio anterior a la prueba (1.4).

## 2.2b Productos nuevos

### Por qué se amplía

Los 981 productos regulares suman el 46,3 % del importe vendido en la prueba. Los demás se quedaban sin previsión ni pedido, y el grupo que más pesa es el de los productos nuevos. Un producto es **nuevo** si el lunes en que empieza el periodo cumple (D-34):

$$13 \le T - f_i + 1 \le 52 \quad\text{y}\quad \frac{\#\{t \in [f_i, T] : y_{i,t} > 0\}}{T - f_i + 1} \ge 0{,}75$$

Es la misma exigencia de venta que en los regulares, con menos historia. Son **353 productos** y el 20,9 % del importe. Con ellos, la previsión cubre el **67,3 %**. Los más recientes se añaden [más abajo](#productos-recientes-y-lanzamientos).

> **Esta ampliación se decidió después de ver los resultados de la prueba con los 981 regulares.** El método y los parámetros se eligieron solo con semanas anteriores al 12-9-2011 y se guardaron en el commit `e0c542c` antes de calcular ningún resultado de los nuevos en la prueba. Aun así, no es una prueba tan limpia como la primera, y por eso sus cifras van siempre aparte.

### Cómo se eligió el método

Dos ensayos de 12 semanas, con la misma forma que la prueba. En cada uno se vuelve a formar el grupo con lo que se sabía al empezar. Usar los 353 de septiembre habría sido hacer trampa, porque ya se sabe que siguieron vendiendo.

| Ensayo | Nuevos | Regulares |
| --- | --- | --- |
| 28-3 a 19-6-2011 | 303 | 955 |
| 20-6 a 11-9-2011 | 258 | 968 |

Las variables son las de la [1.4](#14-previsión-y-pedido), con dos cambios: las medias largas usan las semanas que haya, a partir de 6, y las del año anterior quedan vacías. La dinámica de la tienda se mide con los regulares, para que un lanzamiento no parezca una subida general.

| Previsión | Error a 1 semana | Error a 2 semanas |
| --- | --- | --- |
| Media de 6 semanas | 72,3 % | 62,2 % |
| LightGBM entrenado solo con los regulares | 63,6 % | 55,2 % |
| **LightGBM entrenado con regulares y nuevos** | **63,4 %** | **54,8 %** |
| LightGBM entrenado solo con los nuevos | 64,2 % | 55,2 % |

Se elige el conjunto, que tiene el menor error a los dos plazos (D-35). La ventaja sobre entrenar solo con los regulares es muy pequeña: **lo aprendido de los productos con historia sirve casi igual para los nuevos**.

El pedido se ajusta como en la D-22, con el menor valor que llega al 95 % de semanas sin faltas en los dos ensayos juntos: colchón del 160 % para la regla simple y cuantil 0,95 para el modelo (D-36).

### Resultado en la prueba

12 semanas, del 12-9-2011 al 4-12-2011, solo con los 353 nuevos:

| | Regla simple | Modelo |
| --- | --- | --- |
| Error a 1 semana (4.236 casos) | 52,7 % | **50,3 %** (gana en 9 de 12 semanas) |
| Error a 2 semanas (3.883 casos) | 44,5 % | **42,8 %** (gana en 10 de 11) |
| Stock medio, a precio de coste | 101.050 £ | **91.934 £ (−9 %)** |
| Semanas con ventas en las que no faltó nada | 94,6 % | **96,3 %** |
| Unidades servidas | **95,3 %** | 94,7 % |
| Coste de mantener stock y margen perdido, 12 semanas | 32.773 £ | 31.629 £ |

- **El modelo mejora a la regla simple, pero menos que en los regulares**: 2,4 puntos de error frente a 4,8, y un 9 % menos de stock frente a un 21 %.
- **La mejora depende de qué se iguale.** Con el 95 % de semanas sin faltas necesita un 22 % menos de stock (82.897 £ frente a 106.044 £). Con el 95 % de unidades servidas, casi lo mismo (96.425 £ y 96.841 £). Estas cifras interpolan con las ventas ya conocidas, como en la 1.4.
- **El coste es parecido.** La diferencia es de un 3,5 %, demasiado pequeña para hablar de ahorro.

### ¿Son más difíciles de prever?

Se esperaba que sí, y no ha sido así: el modelo falla un 50,3 % en los nuevos y un 53,1 % en los regulares. Una parte se explica porque venden más, una mediana de 38 unidades por semana frente a 31, y el error baja con el volumen. Con volúmenes parecidos tampoco fallan más:

| Media de las 6 semanas anteriores | Error en nuevos | Error en regulares |
| --- | --- | --- |
| Hasta 10 unidades | 80,6 % | 83,3 % |
| De 10 a 30 | 65,2 % | 69,5 % |
| De 30 a 60 | 59,5 % | 61,7 % |
| Más de 60 | 45,9 % | 48,0 % |

Tampoco se ve que menos historia dé más error: 49,3 % en los 180 productos con 13 a 26 semanas, 51,2 % en los 49 con 27 a 39 y 52,8 % en los 124 con 40 a 52. Son descripciones de un solo otoño, no una regla general.

### Ejemplos

- **«Set of 3 Regency Cake Tins»**, 14 semanas de historia al empezar la prueba. El 19-9-2011 el modelo fija un nivel de 825, hay 639 y pide 186. La regla fija 959, tiene 661 y pide 298. En las 12 semanas no faltó con ninguna de las dos.
- **«Rabbit Night Light»**, 18 semanas, es el caso contrario: vendió 14.523 unidades en la prueba, y faltaron 4.954 con el modelo y 4.024 con la regla. Ningún método anticipó el salto.

### Productos recientes y lanzamientos

Quedaban 345 productos con menos de 13 semanas de historia al empezar la prueba o lanzados durante ella. No se pueden prever desde el primer lunes, así que **cada uno entra durante el periodo**: el primer lunes en que reúne 6 semanas de historia y ha vendido en el 75 % o más de ellas (D-37). Seis es lo que necesita la regla simple para calcular su media.

| 345 productos | Parte del importe de la prueba |
| --- | --- |
| Entran 240, ventas desde que entran | **8,2 %** |
| Esos 240, ventas antes de entrar | 6,5 % |
| Los 105 que no llegan a entrar | 1,2 % |

Con los tres grupos, la previsión cubre el **75,4 %** de las ventas de la prueba. El primer pedido de un lanzamiento sigue siendo una decisión de la tienda.

El método se eligió con los mismos dos ensayos, en los que entran 121 y 226 productos, y se guardó en el commit `bff8ef5` antes de calcular ningún resultado de este grupo en la prueba:

| Previsión | Error a 1 semana | Error a 2 semanas |
| --- | --- | --- |
| Media de 6 semanas | 64,2 % | 55,5 % |
| LightGBM entrenado solo con los regulares | 57,0 % | 50,4 % |
| LightGBM entrenado con regulares y nuevos | 56,3 % | 49,3 % |
| LightGBM entrenado con todos | 56,0 % | 49,0 % |
| **LightGBM entrenado con todos, con la edad del producto** | **55,2 %** | **47,7 %** |

La edad son las semanas desde la primera venta, hasta 52. Mejora en los dos ensayos y a los dos plazos (D-38). El ajuste del pedido da un colchón del 130 % para la regla simple y el cuantil 0,95 para el modelo (D-39).

Resultado en la prueba, solo con los 240 que entran y desde que entran:

| | Regla simple | Modelo |
| --- | --- | --- |
| Error a 1 semana (1.544 casos) | 55,0 % | **47,8 %** (gana en 9 de 12 semanas) |
| Error a 2 semanas (1.304 casos) | 46,9 % | **40,9 %** (gana en 9 de 11) |
| Stock medio, a precio de coste | 40.833 £ | **37.607 £ (−8 %)** |
| Semanas con ventas en las que no faltó nada | 95,7 % | **96,4 %** |
| Unidades servidas | 96,2 % | **96,6 %** |
| Coste de mantener stock y margen perdido, 12 semanas | 6.757 £ | 6.809 £ |

El modelo prevé bastante mejor que la regla y necesita algo menos de stock, con el mismo coste.

Ejemplo, «Set 12 Colour Pencils Dolly Girl»: entra el 31-10-2011. El 14-11 el modelo fija un nivel de 663, hay 546 y pide 117. La regla fija 1.068, tiene 942 y pide 126. No faltó con ninguna de las dos.

### Comprobaciones

- **Los regulares no cambian:** al repetir el examen de la 1.4 con el código nuevo, sus archivos de resultados salen idénticos.
- **Mismo criterio que dbt:** al formar los grupos el 12-9-2011 salen los mismos 981 regulares que en `dim_producto`.
- **Sin mirar al futuro:** un test cambia todas las ventas desde el primer lunes y comprueba que ni el grupo, ni el precio, ni la previsión de ese lunes se mueven. Otro hace lo mismo con los recientes, a mitad del periodo.
- **Cifras publicadas:** los tests rehacen el stock, el servicio y el coste a partir de `resultados/pedidos_nuevos.parquet` y `pedidos_recientes.parquet`.

### Limitaciones

- **No es una prueba cerrada**, por lo explicado arriba.
- **Una cuarta parte de las ventas sigue fuera:** los productos que venden a saltos, antiguos (11,6 %) o nuevos (5,2 %), y las primeras semanas de cada lanzamiento.
- **Stock al entrar:** se supone que cada producto reciente entra con el almacén en su primer nivel objetivo, como los demás al empezar la prueba.
- **Limpieza con datos posteriores:** los ensayos usan la limpieza de la 1.1, que aprovecha todas las semanas anteriores a la prueba para decidir qué pedidos grandes son habituales y qué es una semana normal.
- **Grupos distintos:** las cifras de nuevos y recientes no se pueden comparar entre sí como si solo cambiara la edad. También cambian los productos y las semanas.
- **Todavía no están en la web ni en las consultas.** Las tablas tienen las mismas columnas que las de los regulares para poder añadirlos. Falta decidir su fiabilidad, porque no tienen 25 lunes anteriores con los que medirla (D-31).

## Registro de decisiones

| D-n | Decisión | Criterio |
| --- | --- | --- |
| D-1 | Contar una sola vez el tramo que repiten las dos hojas | Las 22.523 líneas son idénticas en ambas |
| D-2 | Quitar copias exactas y conservar una línea | Mismos valores en todas las columnas. |
| D-3 | Usar solo códigos de cinco cifras con letras opcionales | Excluye portes, ajustes, vales y pruebas |
| D-4 | Anular ventas canceladas en un día, por factura entera o por cantidad de al menos una semana normal | Las anulaciones grandes parecen correcciones, no devoluciones. |
| D-5 | Excluir líneas de 500 unidades o más, salvo en productos que las tienen en 6 meses distintos o más antes de la prueba | Separa pedidos excepcionales de demanda habitual. |
| D-6 | Venta regular: ventas en al menos el 75 % de las semanas desde la primera venta | Fijado antes de ver los datos. |
| D-7 | Exigir 53 semanas de historia antes de la prueba | El modelo usa la misma semana del año anterior. |
| D-8 | Prueba de 12 semanas, del 12-9-2011 al 4-12-2011 | Reparto 77/23 por fechas. |
| D-9 | Excluir la semana del 5-12-2011 | Está incompleta: los datos acaban el viernes 9 |
| D-10 | Nombre del producto: el más usado en sus últimos 90 días con venta | Da el nombre actual sin depender de unas pocas líneas finales |
| D-11 | Excluir los productos de código `DCGS` con un motivo propio | Son productos reales, pero solo suman 124 líneas de venta (265 unidades y 1.154,72 £, menos del 0,01 % del importe) en 16 códigos, y ninguno llega a venta regular |
| D-12 | Excluir las 2 líneas de la cesta de 60 piezas del código 22502 | Es otro producto, unas 100 veces más caro, y una de las líneas fue anulada |
| D-13 | Contar como un solo producto los códigos que cambian de color, estampado o tamaño | Es el mismo tipo de artículo, repuesto con pequeñas diferencias |
| D-14 | Unir los pedidos apuntados en dos líneas, una con las unidades a precio 0 y otra con el importe. Si falta la de unidades, excluir la del importe | Recupera la venta real. Solo se aplica con un precio de 50 veces o más el habitual; la siguiente línea más cara está a 44 veces |
| D-15 | Tratar como cierre las semanas sin ninguna venta en toda la tienda | Son 2, ambas en Navidad. Contarlas como 0 bajaría la media de todos los productos |
| D-16 | Venta media: 6 semanas abiertas anteriores | Menor error medio al anticipar la semana siguiente, medido antes de la prueba |
| D-17 | Clases ABC con cortes del 80 % y el 95 % del importe | Convención habitual para ordenar productos por importancia |
| D-18 | Prever con un LightGBM pequeño, común a todos los productos, en proporción al nivel reciente | Menor error en 26 semanas anteriores a la prueba; uno más grande no mejora |
| D-19 | Coste de compra: 50 % del precio de venta | Referencia fiscal de tiendas de regalos (44-56 %). Es un supuesto |
| D-20 | Plazo de entrega: 1 semana, con una prueba aparte de 4 | Coincide con mayoristas británicos con existencias. Es un supuesto |
| D-21 | Objetivo: que no falte nada en el 95 % de las semanas con ventas. Mantener stock cuesta un 25 % al año | Valores de la versión 1. Son supuestos |
| D-22 | Pedir hasta el cuantil 0,95 de la venta de dos semanas; la regla simple usa un colchón del 180 % | Menor valor de cada método que llegó al objetivo antes de la prueba |
| D-23 | Ejecutar los tests en GitHub con una muestra fija de 37 códigos, con su historia completa | Cubre todos los motivos de exclusión, no depende de otra web y ocupa 0,4 MB |
| D-24 | Repetir la limpieza con los datos completos cuando cambia algo que puede afectarla | La muestra detectó 4 de 7 errores nuevos; los datos completos, los 7 |
| D-25 | Mantener DuckDB como base y usar Databricks como segundo motor, lanzado a mano | Nada depende de la cuota ni de que la cuenta siga activa |
| D-26 | Comparar los dos motores con 29 cifras de control dentro del propio `dbt build` | Detecta cambios en filas, textos e importes sin descargar las tablas |
| D-27 | Ejecutar dbt dentro de Databricks, leyendo este repositorio público | No hace falta crear ni guardar ninguna clave |
| D-28 | Redondear el importe semanal a 6 decimales antes de entrenar | Sin redondear, las cifras del modelo cambiaban en cada ejecución por el orden de las sumas |
| D-29 | Usar la media de 5 entrenamientos con distinta semilla | Reduce a menos de la mitad el cambio por producto entre repeticiones, medido antes de la prueba. Más entrenamientos aportan poco |
| D-30 | Dos avisos de que algo se puede agotar: urgente si el stock no cubre la previsión central de una semana, y en riesgo si no cubre el cuantil 0,8. Por defecto, solo los urgentes | En los urgentes se cumplen 3 de cada 4 avisos. Al añadir los productos en riesgo se cumple algo más de la mitad, pero se escapan menos faltas. Cuánto riesgo aceptar lo decide quien usa la web |
| D-31 | Fiabilidad por producto: error a dos semanas antes de la prueba, en tres grupos iguales | No usa la prueba para formar los grupos, y la separación se mantiene en ella |
| D-32 | Stock que sobra: lo que supera el nivel que busca el modelo | Es el mismo nivel con el que se decide el pedido, sin añadir otro criterio |
| D-34 | Prever también los productos nuevos: de 13 a 52 semanas de historia y venta en el 75 % o más de ellas. Sus cifras se publican aparte | Son 353 productos y el 20,9 % de las ventas de la prueba. Se decidió después de abrirla, así que no se mezclan con los 981. Decidido por Sergio |
| D-35 | Preverlos con un LightGBM entrenado con regulares y nuevos a la vez, sin tocar el de los regulares | Menor error a los dos plazos en dos ensayos anteriores a la prueba, aunque por poco |
| D-36 | Pedido de los nuevos: cuantil 0,95; la regla simple usa un colchón del 160 % | Menor valor de cada método que llegó al objetivo en esos ensayos, como en la D-22 |
| D-37 | Prever también los productos con menos de 13 semanas y los lanzados durante el periodo, cada uno desde el primer lunes en que reúne 6 semanas de historia con venta en el 75 % o más | Seis semanas es lo mínimo para calcular la regla simple con la que se compara. Suben la cobertura al 75,4 %. Sus cifras van aparte. Decidido por Sergio |
| D-38 | Preverlos con un LightGBM entrenado con todos los productos y con la edad como variable | Menor error a los dos plazos en los dos ensayos anteriores a la prueba |
| D-39 | Pedido de los recientes: cuantil 0,95; la regla simple usa un colchón del 130 % | Menor valor de cada método que llegó al objetivo en esos ensayos, como en la D-22 |
