# El proceso, explicado

## 1.1 Datos y viabilidad

**Qué hicimos.** Descargamos dos años de ventas, quitamos lo que no era demanda real y contamos cuántos productos se venden con regularidad.

**Por qué así.** Si se prevé con datos sin limpiar, el modelo aprende errores. Quitar todas las cancelaciones tampoco es correcto: quien devuelve dos tazas de doce sí las pidió, y la tienda tuvo que servirlas.

**Qué esperábamos.** Al menos 200 productos con venta regular. Con menos, había que parar y replantear el proyecto.

**Qué salió.** 981 productos. El recuento apenas cambia con los criterios de limpieza que probamos: entre 972 y 984.

### Ejemplo: error corregido al momento

El 7 de junio de 2010 se vendieron 830 «Lunch Bag Woodland» y se anularon 3 minutos después. Una semana normal de ese producto son 177. Se quitan.

### Ejemplo: factura anulada días después

El 24 de julio de 2011 se vendieron 432 «Place Setting White Heart» y se cancelaron 10 días más tarde. Al principio lo tratamos como devolución, pero Sergio sospechó que era un error. La factura 561039 le dio la razón en lo principal: se cancelaron sus 8 líneas completas. No sabemos si fue un error o un pedido anulado, pero no es una devolución parcial. Se quita.

### Ejemplo: pedido excepcional

El 27 de septiembre de 2010 alguien compró 4.992 tazas «Multicolour Spring Flower». Una semana normal son 13, y ese producto solo tuvo tres pedidos de 500 o más en dos años. Se quita.

### Ejemplo: pedidos grandes habituales

«Brocade Ring Purse» recibió pedidos de 500 o más en 18 meses distintos antes de la prueba. Al principio los quitábamos todos, pero Sergio vio que se repetían demasiado para ignorarlos. Se conservan en los 16 productos que los reciben a menudo.

### Ejemplo: compras grandes habituales

«Jumbo Bag Red White Spotty» tiene 358 ventas de entre 100 y 499 unidades en 99 semanas. Es demanda de casi todas las semanas, así que se conserva.
