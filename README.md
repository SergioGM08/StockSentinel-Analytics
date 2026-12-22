# StockSentinel-Analytics

[![tests](https://github.com/SergioGM08/StockSentinel-Analytics/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/SergioGM08/StockSentinel-Analytics/actions/workflows/tests.yml)

Qué pedir cada semana, cuánto y por qué, a partir de las ventas reales de una tienda online.

**Estado:** minifase 1.5 terminada (tests automáticos en cada cambio). Siguiente: 1.6, los modelos de dbt en Databricks.

## Resultado hasta ahora

981 productos tienen venta regular y sirven para prever la demanda. El mínimo fijado para seguir era 200.

Las 1.067.371 líneas del original están explicadas: 997.453 son demanda y cada una de las demás tiene un motivo de exclusión. dbt y Python dan el mismo resultado.

Las métricas de ventas por semana y producto están en SQL y coinciden con el mismo cálculo en pandas. El 80 % del importe sale de 820 de los 3.810 productos vendidos en el año anterior a la prueba.

En 12 semanas que el modelo no había visto, el pedido basado en la previsión necesita un **21 % menos de stock** que la regla simple (media de 6 semanas más un colchón) y evita faltas en más semanas: 94,8 % frente a 93,7 %. El coste total es casi igual, porque cuando falla deja sin servir más unidades. El stock, el plazo de entrega y los costes son simulados ([supuestos](docs/metodologia.md#supuestos-del-pedido)).

## Cómo repetirlo

```bash
pip install -r requirements.txt
python src/descargar.py    # descarga los datos y elimina el identificador de cliente
python src/viabilidad.py   # aplica los criterios y escribe resultados/viabilidad.json
cd dbt && dbt build --profiles-dir . && cd ..   # limpieza, modelo en estrella y tests
python src/comparar_dbt.py # comprueba que dbt y Python coinciden
python src/comparar_metricas.py  # repite las métricas en pandas y las compara
python src/elegir_ventana.py     # error de cada ventana de la venta media
python src/comparar_reglas.py    # media reciente frente a ventas del año anterior
python src/validar_modelos.py    # elige el modelo sin mirar la prueba
python src/calibrar_pedido.py    # ajusta el pedido sin mirar la prueba
python src/examen_final.py       # resultado en las 12 semanas de prueba
python src/sensibilidad_plazo.py # qué cambia si el pedido tarda 4 semanas
python -m pytest tests           # tests de la previsión y la simulación
```

## Tests automáticos

Con cada cambio, GitHub Actions ejecuta la limpieza, los tests de dbt y Python y las comparaciones con pandas sobre una [muestra pequeña](tests/datos/README.md) de los datos. Si el cambio puede afectar a la limpieza, repite además las comprobaciones con los datos completos. Las cifras de este README salen siempre de los datos completos. Más detalle en la [metodología](docs/metodologia.md#15-tests-automáticos).

## Documentación

- [Metodología y registro de decisiones](docs/metodologia.md)
- [Criterios propios y supuestos](docs/metodologia.md#criterios-propios-y-supuestos)
- [Cierre de la minifase 1.1](docs/cierres/01-1.1-datos-y-viabilidad.md)
- [Cierre de la minifase 1.2](docs/cierres/02-1.2-dbt-y-limpieza.md)
- [Cierre de la minifase 1.3](docs/cierres/03-1.3-metricas-y-calidad.md)
- [Cierre de la minifase 1.4](docs/cierres/04-1.4-prevision-y-pedido.md)
- [Cierre de la minifase 1.5](docs/cierres/05-1.5-tests-automaticos.md)

## Datos

Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Este proyecto los limpia y adapta; el archivo original no se incluye en el repositorio, solo una muestra del 3 % sin identificador de cliente para los tests.

Los datos no traen stock, plazos de entrega ni costes de compra. Los que se usan son simulados.

La primera versión del proyecto, con otros datos, está en [StockSentinel](https://github.com/SergioGM08/StockSentinel).
