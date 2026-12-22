# StockSentinel-Analytics

Qué pedir cada semana, cuánto y por qué, a partir de las ventas reales de una tienda online.

**Estado:** minifase 1.1 (datos y viabilidad) en revisión. Siguiente: 1.2, dbt y limpieza.

## Resultado hasta ahora

981 productos tienen venta regular y sirven para prever la demanda. El mínimo fijado para seguir era 200.

## Cómo repetirlo

```bash
pip install -r requirements.txt
python src/descargar.py    # descarga los datos y elimina el identificador de cliente
python src/viabilidad.py   # aplica los criterios y escribe resultados/viabilidad.json
```

## Documentación

- [Metodología y registro de decisiones](docs/metodologia.md)
- [Criterios propios y supuestos](docs/metodologia.md#criterios-propios-y-supuestos)
- [El proceso explicado con ejemplos](docs/explicado.md)
- [Cierre de la minifase 1.1](docs/cierres/01-1.1-datos-y-viabilidad.md)

## Datos

Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Este proyecto los limpia y adapta; el archivo original no se incluye en el repositorio.

Los datos no traen stock. Cuando se use, será simulado y se indicará.

La primera versión del proyecto, con otros datos, está en [StockSentinel](https://github.com/SergioGM08/StockSentinel).
