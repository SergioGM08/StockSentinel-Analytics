# StockSentinel-Analytics · SQL, dbt, Python y LightGBM

[Español](#español) · [English](#english)

[![tests](https://github.com/SergioGM08/StockSentinel-Analytics/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/SergioGM08/StockSentinel-Analytics/actions/workflows/tests.yml)
[![datos completos](https://github.com/SergioGM08/StockSentinel-Analytics/actions/workflows/datos-completos.yml/badge.svg?branch=main)](https://github.com/SergioGM08/StockSentinel-Analytics/actions/workflows/datos-completos.yml)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-1.12-FF694B?logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-2.0-FFF000?logo=duckdb&logoColor=black)
![Databricks](https://img.shields.io/badge/Databricks-Free%20Edition-FF3621?logo=databricks&logoColor=white)
![LightGBM](https://img.shields.io/badge/LightGBM-cuantiles-2E8B57)
[![Licencia: PolyForm Noncommercial](https://img.shields.io/badge/licencia-PolyForm%20Noncommercial-6E40C9)](LICENSE.md)

---

## Español

**Qué pedir cada semana, cuánto y por qué, a partir de las ventas reales de una tienda online.** Limpieza y métricas en SQL con dbt, previsión y simulación del pedido en Python, y tests automáticos en GitHub.

La idea: no pedir «lo que se espera vender», sino **lo que hace falta para que no falte nada en el 95 % de las semanas**. Antes hay que saber qué fue una venta de verdad: de 1.067.371 líneas, unas 70.000 quedan fuera, sobre todo copias, cancelaciones y códigos que no son productos, y cada una tiene su motivo.

> **Extensión de [StockSentinel](https://github.com/SergioGM08/StockSentinel).** Aquel proyecto resolvió la previsión y la política de pedido con un informe en Power BI. Este lleva la misma idea a otros datos y añade la parte de ingeniería: SQL, dbt, tests de datos y ejecución automática.

**Estado:** primera entrega terminada (datos, previsión, pedido, tests y Databricks). Segunda en marcha: ya están las consultas que usará el asistente y sigue la web con el pedido de la semana. La previsión cubre además 593 [productos nuevos o recientes](#productos-nuevos) ([hoja de ruta](#hoja-de-ruta)).

---

### Resultados clave

Datos reales de Online Retail II: 1.067.371 líneas de venta y 981 productos con venta regular. Las cifras de previsión y pedido son de 12 semanas que el modelo no vio al entrenar. **El stock, el plazo de entrega y los costes son simulados.**

| | Resultado |
|---|---|
| **Stock necesario** | **21 % menos** que la regla simple |
| **Semanas sin faltas** | 94,9 %, frente al 93,7 % de la regla simple |
| **Coste total** (almacenaje y margen perdido) | Casi igual: 63.685 £ frente a 63.107 £ |
| **Error de la previsión** | **53 %** (WAPE por producto y semana), frente al 58 % de la media de 6 semanas |
| **Datos explicados** | El 100 % de las líneas: 997.453 son demanda y cada una de las demás tiene un motivo de exclusión |

La **regla simple** es la referencia con la que se compara: la media de las 6 últimas semanas más el mismo colchón para todos los productos.

#### Qué significa para el negocio

1. **Menos dinero parado, pero no un coste menor.** El stock medio baja de 256.000 £ a 203.000 £. Cuando el modelo falla, deja sin servir más unidades, y ese margen perdido compensa lo que ahorra en almacén.
2. **Un 53 % de error por producto es alto, y buena parte es ruido.** En las semanas usadas para elegir el modelo, la mejor cifra fija por producto, escogida conociendo ya las ventas, fallaba un 58 %; el modelo, sin conocerlas, un 60 %.
3. **Por eso no se pide lo previsto.** Se pide lo necesario para cubrir casi todas las semanas, con más colchón para los productos irregulares.

![Stock medio frente a semanas sin faltas de cada política](docs/img/stock_servicio.png)

El stock de cada curva se calcula con las ventas de la prueba ya conocidas. Solo los puntos grandes son un resultado que se habría podido obtener entonces.

#### Un ejemplo

«Lunch Bag Woodland», lunes 19 de septiembre de 2011:

| | Hasta cuánto llenar | Hay | Se pide |
|---|---|---|---|
| Regla simple | 1.310 | 1.130 | 180 |
| **Modelo** | **730** | **623** | **107** |

En las 12 semanas no faltó ninguna bolsa con ninguno de los dos métodos.

#### Productos nuevos

Los 981 regulares tienen al menos un año de historia y suman el 46 % de las ventas de la prueba. Con dos grupos más, la previsión llega al **75 %**:

- **Nuevos:** 353 productos, de 13 a 52 semanas de historia.
- **Recientes:** 240 productos con menos historia o lanzados durante la prueba. Cada uno entra al reunir 6 semanas.

| 12 semanas | Nuevos: regla | Nuevos: modelo | Recientes: regla | Recientes: modelo |
|---|---|---|---|---|
| **Error de la previsión** | 52,7 % | **50,3 %** | 55,0 % | **47,8 %** |
| **Stock medio** | 101.050 £ | **91.934 £ (−9 %)** | 40.833 £ | **37.607 £ (−8 %)** |
| **Semanas sin faltas** | 94,6 % | **96,3 %** | 95,7 % | **96,4 %** |
| **Unidades servidas** | **95,3 %** | 94,7 % | 96,2 % | **96,6 %** |
| **Coste total** | 32.773 £ | 31.629 £ | 6.757 £ | 6.809 £ |

El modelo necesita menos stock que la regla, aunque la ventaja es menor que en los regulares, y el coste es parecido. **Esta ampliación se decidió después de ver los resultados de los 981**, y por eso va aparte. El método se eligió solo con semanas anteriores a la prueba ([detalle](docs/metodologia.md#22b-productos-nuevos)).

#### Cómo se ha medido (sin hacer trampa)

- **Prueba cerrada, para los 981 regulares:** el modelo y los ajustes del pedido se guardaron en el commit `7e5347e` antes de abrir las 12 semanas.
- **Sin mirar al futuro:** un test cambia las ventas posteriores y comprueba que la previsión no se mueve.
- **Doble cálculo:** la limpieza y las métricas se hacen en SQL y en Python, y deben coincidir.
- **Repetible:** instalado desde cero en Windows y en Linux, da las mismas cifras ([detalle](docs/metodologia.md#17-primera-publicación)).

---

### Qué añade a StockSentinel

| | [StockSentinel](https://github.com/SergioGM08/StockSentinel) | StockSentinel-Analytics |
|---|---|---|
| **Datos** | Walmart (M5), 3 tiendas | Online Retail II, una tienda online, con nombres de producto y una licencia que permite publicarlos |
| **Preparación** | Python | SQL con dbt, en DuckDB y en Databricks, con el motivo de cada exclusión |
| **Comprobación** | Tests de Python | 39 tests de datos, comparación de dbt con Python y ejecución automática en GitHub |
| **Previsión** | Cuatro modelos comparados | Un LightGBM adaptado a menos historia |
| **Presentación** | Informe en Power BI | Web con asistente (segunda entrega, pendiente) |

Las cifras de los dos proyectos no se pueden comparar: cambian los datos, el periodo y los supuestos.

### Cómo funciona

```mermaid
flowchart LR
    A[Online Retail II] --> B[Limpieza<br/>dbt + DuckDB]
    B --> C[Modelo en estrella<br/>y métricas]
    C --> D[Previsión<br/>LightGBM]
    D --> E[Pedido semanal<br/>y simulación]
    E --> G[Consultas<br/>del asistente]
    B -.-> F[Exclusiones<br/>con su motivo]
```

1. **Limpieza** (`dbt/`): repeticiones, cancelaciones, pedidos excepcionales y errores de registro. Cada regla es un archivo SQL.
2. **Modelo en estrella y métricas** (`dbt/models/marts/`): una tabla de ventas con producto, fecha y país, y métricas por semana.
3. **Previsión** (`src/prevision.py`): un único modelo aprende de los 981 productos a la vez.
4. **Pedido** (`src/pedido.py`): cada lunes se pide hasta el nivel que las ventas de dos semanas solo superarían 5 de cada 100 veces.
5. **Consultas** (`app/consultas.py`): seis funciones que responden a preguntas como «¿qué pasa si pido la mitad?». El asistente elegirá una y explicará el resultado, sin calcular nada por su cuenta ([detalle](docs/metodologia.md#21-consultas-del-asistente)).

### La previsión y el pedido

| Pieza | La idea | La matemática, en sencillo |
|---|---|---|
| **Regla simple** | «Venderemos la media de las últimas semanas, más un margen» | *Nivel = media de 6 semanas × 2 semanas × 2,8*. El colchón del 180 % es el menor que llegó al objetivo antes de la prueba |
| **Previsión (LightGBM)** | Muchos árboles de decisión pequeños; cada uno corrige el error de los anteriores | Aprende la venta en proporción al nivel reciente de cada producto, con ventas pasadas, precio y época del año. Es la media de 5 entrenamientos, para que el pedido no dependa del azar de uno solo |
| **Pedido del modelo** | Más colchón para lo imprevisible y menos para lo estable | *Nivel = cuantil 0,95 de la venta de 2 semanas*. *Pedido = nivel − stock − lo que está en camino* |

**Cómo se mide el error.** *WAPE = Σ |previsión − real| / Σ real*: cuántas unidades se fallan por cada 100 vendidas.

![Error de la previsión por semana](docs/img/prevision_error.png)

---

### Tests automáticos

| Cuándo | Qué se ejecuta |
|---|---|
| En cada cambio | dbt, tests y comparaciones con una [muestra del 3 %](tests/datos/README.md) |
| Si cambia algo que puede afectar a la limpieza | dbt y las comparaciones con los datos completos |

Se introdujeron siete errores a propósito: la muestra detectó 4 y los datos completos, los 7 ([detalle](docs/metodologia.md#15-tests-automáticos)).

### También en Databricks

La limpieza y las métricas se ejecutan además en Databricks Free Edition, con el mismo código de dbt y los datos completos. Terminan en 2 min 26 s, y un test comprueba que 29 cifras de control coinciden con las de DuckDB ([detalle](docs/metodologia.md#16-dbt-en-databricks)).

![Ejecución terminada en Databricks](docs/img/databricks_ejecucion.png)

Es una demostración que se lanza a mano: para este volumen de datos, DuckDB es suficiente.

### Supuestos

| Supuesto | Valor |
|---|---|
| Coste de compra | 50 % del precio de venta |
| Plazo de entrega | 1 semana, con una prueba aparte de 4 |
| Mantener stock | 25 % de su coste al año |
| Objetivo | Que no falte nada en el 95 % de las semanas con ventas |

La fuente de cada uno, y qué pasa si es falso, está en la [metodología](docs/metodologia.md#supuestos-del-pedido).

---

### Puesta en marcha (Windows)

Hacen falta [Python 3.13](https://www.python.org/downloads/) y [git](https://git-scm.com/downloads).

```powershell
git clone https://github.com/SergioGM08/StockSentinel-Analytics.git
cd StockSentinel-Analytics
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

En Linux o macOS cambian dos líneas: `python3.13 -m venv .venv` y `source .venv/bin/activate`.

### Ejecución

Desde la raíz del proyecto, en este orden. Todo junto tarda aproximadamente una hora; casi todo se va en los nueve pasos que entrenan el modelo.

```powershell
python src/descargar.py           # descarga los datos y elimina el identificador de cliente
python src/viabilidad.py          # aplica los criterios y escribe resultados/viabilidad.json
cd dbt
dbt build --profiles-dir .        # limpieza, modelo en estrella y tests de datos
cd ..
python src/comparar_dbt.py        # comprueba que dbt y Python coinciden
python src/comparar_metricas.py   # repite las métricas en pandas y las compara
python src/preparar_databricks.py # opcional: archivo y cifras de control para Databricks
python src/elegir_ventana.py      # error de cada ventana de la venta media
python src/comparar_reglas.py     # media reciente frente a ventas del año anterior
python src/validar_modelos.py     # elige el modelo sin mirar la prueba
python src/calibrar_pedido.py     # ajusta el pedido sin mirar la prueba
python src/examen_final.py        # resultado en las 12 semanas de prueba
python src/preparar_consultas.py  # previsiones y fiabilidad que leen las consultas
python src/validar_nuevos.py      # elige el método de los productos nuevos sin mirar la prueba
python src/examen_nuevos.py       # resultado de los productos nuevos, aparte
python src/validar_recientes.py   # lo mismo para los recientes y los lanzamientos
python src/examen_recientes.py    # resultado de los recientes, aparte
python src/sensibilidad_plazo.py  # qué cambia si el pedido tarda 4 semanas
python src/graficos.py            # gráficos de docs/img/
python -m pytest tests            # tests de la previsión, la simulación y las consultas
```

### Estructura

```
.github/workflows/  # tests automáticos
dbt/                # limpieza, modelo en estrella, métricas y tests de datos
app/                # consultas del asistente
src/                # descarga, comprobaciones, previsión, pedido y gráficos
tests/              # tests de Python y muestra de datos
resultados/         # cifras, pedidos y previsiones de la prueba
docs/               # metodología, decisiones y cierre de cada minifase
data/               # datos completos y base de datos (no se versiona)
```

### Hoja de ruta

| Minifase | Estado |
|---|---|
| 1.1 Datos y viabilidad | ✅ [Cierre](docs/cierres/01-1.1-datos-y-viabilidad.md) |
| 1.2 dbt y limpieza | ✅ [Cierre](docs/cierres/02-1.2-dbt-y-limpieza.md) |
| 1.3 Métricas y calidad | ✅ [Cierre](docs/cierres/03-1.3-metricas-y-calidad.md) |
| 1.4 Previsión y pedido | ✅ [Cierre](docs/cierres/04-1.4-prevision-y-pedido.md) |
| 1.5 Tests automáticos | ✅ [Cierre](docs/cierres/05-1.5-tests-automaticos.md) |
| 1.6 dbt en Databricks | ✅ [Cierre](docs/cierres/06-1.6-dbt-en-databricks.md) |
| 1.7 Primera publicación | ✅ [Cierre](docs/cierres/07-1.7-primera-publicacion.md) |
| 2.1 Consultas del asistente | ✅ [Cierre](docs/cierres/08-2.1-consultas-del-asistente.md) |
| 2.2b Productos nuevos | ✅ [Cierre](docs/cierres/10-2.2b-productos-nuevos.md) |
| 2.2 a 2.7 Web con el pedido, asistente y aviso semanal | Pendiente |

### Documentación

- [Metodología](docs/metodologia.md): reglas, fórmulas, resultados y limitaciones de cada paso
- [Registro de decisiones](docs/metodologia.md#registro-de-decisiones): qué se eligió y por qué
- [Criterios propios y supuestos](docs/metodologia.md#criterios-propios-y-supuestos) de la limpieza

### Limitaciones

- **Un solo otoño:** la prueba son 12 semanas de campaña y no representan un año entero.
- **Ventas, no demanda:** si la tienda agotó un producto, los datos no lo dicen.
- **Costes supuestos:** el resultado económico cambia si los reales son distintos.
- **Pedidos excepcionales:** los de 500 unidades o más quedan fuera, salvo en productos que los reciben a menudo.

### Datos

Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Este proyecto los limpia y adapta. El archivo original no se incluye en el repositorio, solo una muestra del 3 % sin identificador de cliente para los tests.

### Tecnologías

Python 3.13 · SQL · dbt · DuckDB · Databricks · pandas · LightGBM · pytest · GitHub Actions

### Licencia

Código disponible bajo la licencia [PolyForm Noncommercial 1.0.0](LICENSE.md): puedes verlo, probarlo y modificarlo para fines no comerciales (estudio, investigación, proyectos personales).

**El uso comercial necesita una licencia aparte**, también si es para uso interno de una empresa o para dar servicio a un cliente. Si te interesa, contacta conmigo a través de mi [perfil de GitHub](https://github.com/SergioGM08).

La licencia cubre el código y la documentación de este proyecto. Los datos de Online Retail II, incluida la muestra, siguen bajo CC BY 4.0, y las librerías de terceros conservan sus propias condiciones.

---

## English

**What to order each week, how much and why, based on the real sales of an online shop.** Cleaning and metrics in SQL with dbt, forecasting and order simulation in Python, and automated tests on GitHub.

The idea: do not order "what we expect to sell", but **what it takes for nothing to run out in 95% of the weeks**. First you need to know what was a real sale: of 1,067,371 lines, about 70,000 are left out, mostly copies, cancellations and codes that are not products, and each one has its reason.

> **An extension of [StockSentinel](https://github.com/SergioGM08/StockSentinel).** That project solved the forecast and the ordering policy, with a Power BI report. This one takes the same idea to a different dataset and adds the engineering side: SQL, dbt, data tests and automated runs.

> Code, comments and detailed documentation are in Spanish.

**Status:** first release finished (data, forecast, order, tests and Databricks). Second one under way: the queries the assistant will use are ready, and the web app with the weekly order comes next. The forecast also covers 593 [new or recent products](#new-products) ([roadmap](#roadmap)).

---

### Key results

Real data from Online Retail II: 1,067,371 sales lines and 981 products with regular sales. Forecast and order figures come from 12 weeks the model never saw during training. **Stock, lead time and costs are simulated.**

| | Result |
|---|---|
| **Stock needed** | **21% less** than the simple rule |
| **Weeks without stockouts** | 94.9%, against 93.7% for the simple rule |
| **Total cost** (holding and lost margin) | Almost the same: £63,685 against £63,107 |
| **Forecast error** | **53%** (WAPE per product and week), against 58% for the 6-week average |
| **Data accounted for** | 100% of lines: 997,453 are demand and every other line has a reason for exclusion |

The **simple rule** is the benchmark: the average of the last 6 weeks plus the same buffer for every product.

#### What it means for the business

1. **Less cash tied up, but not a lower cost.** Average stock falls from £256,000 to £203,000. When the model falls short, it leaves more units unserved, and that lost margin offsets the saving in holding costs.
2. **A 53% error per product is high, and much of it is noise.** In the weeks used to choose the model, the best fixed figure per product, picked with sales already known, was off by 58%; the model, without knowing them, by 60%.
3. **That is why the order is not the forecast.** It is what is needed to cover almost every week, with a larger buffer for irregular products.

![Average stock against weeks without stockouts for each policy](docs/img/stock_servicio_en.png)

The stock along each curve uses test sales that are already known. Only the large dots are results that could have been obtained at the time.

#### An example

"Lunch Bag Woodland", Monday 19 September 2011:

| | Fill up to | In stock | Order |
|---|---|---|---|
| Simple rule | 1,310 | 1,130 | 180 |
| **Model** | **730** | **623** | **107** |

Neither method ran out of bags during the 12 weeks.

#### New products

The 981 regular products have at least a year of history and make up 46% of test sales. Two more groups take the forecast to **75%**:

- **New:** 353 products, with 13 to 52 weeks of history.
- **Recent:** 240 products with less history or launched during the test. Each one joins once it has 6 weeks.

| 12 weeks | New: rule | New: model | Recent: rule | Recent: model |
|---|---|---|---|---|
| **Forecast error** | 52.7% | **50.3%** | 55.0% | **47.8%** |
| **Average stock** | £101,050 | **£91,934 (−9%)** | £40,833 | **£37,607 (−8%)** |
| **Weeks without stockouts** | 94.6% | **96.3%** | 95.7% | **96.4%** |
| **Units served** | **95.3%** | 94.7% | 96.2% | **96.6%** |
| **Total cost** | £32,773 | £31,629 | £6,757 | £6,809 |

The model needs less stock than the rule, although the advantage is smaller than for regular products, and the cost is similar. **This extension was decided after seeing the results for the 981**, so it is kept separate. The method was chosen only with weeks before the test ([details, in Spanish](docs/metodologia.md#22b-productos-nuevos)).

#### How it was measured (no cheating)

- **Sealed test, for the 981 regular products:** the model and the order settings were saved in commit `7e5347e` before opening the 12 weeks.
- **No look-ahead:** a test changes later sales and checks that the forecast does not move.
- **Calculated twice:** cleaning and metrics are done in SQL and in Python, and must match.
- **Repeatable:** installed from scratch on Windows and Linux, it gives the same figures ([details, in Spanish](docs/metodologia.md#17-primera-publicación)).

---

### What it adds to StockSentinel

| | [StockSentinel](https://github.com/SergioGM08/StockSentinel) | StockSentinel-Analytics |
|---|---|---|
| **Data** | Walmart (M5), 3 stores | Online Retail II, one online shop, with product names and a licence that allows publishing |
| **Preparation** | Python | SQL with dbt, on DuckDB and Databricks, with a reason for every exclusion |
| **Checks** | Python tests | 39 data tests, dbt compared with Python, and automated runs on GitHub |
| **Forecast** | Four models compared | One LightGBM adapted to a shorter history |
| **Presentation** | Power BI report | Web app with an assistant (second release, pending) |

The figures of the two projects cannot be compared: the data, the period and the assumptions are different.

### How it works

```mermaid
flowchart LR
    A[Online Retail II] --> B[Cleaning<br/>dbt + DuckDB]
    B --> C[Star schema<br/>and metrics]
    C --> D[Forecast<br/>LightGBM]
    D --> E[Weekly order<br/>and simulation]
    E --> G[Assistant<br/>queries]
    B -.-> F[Exclusions<br/>with their reason]
```

1. **Cleaning** (`dbt/`): duplicates, cancellations, exceptional orders and recording errors. Each rule is one SQL file.
2. **Star schema and metrics** (`dbt/models/marts/`): a sales table with product, date and country, and weekly metrics.
3. **Forecast** (`src/prevision.py`): a single model learns from all 981 products at once.
4. **Order** (`src/pedido.py`): every Monday, stock is filled up to the level that two weeks of sales would exceed only 5 times in 100.
5. **Queries** (`app/consultas.py`): six functions that answer questions such as "what if I order half?". The assistant will pick one and explain the result, without calculating anything itself ([details, in Spanish](docs/metodologia.md#21-consultas-del-asistente)).

### The forecast and the order

| Piece | The idea | The maths, in plain terms |
|---|---|---|
| **Simple rule** | "We will sell the average of the last few weeks, plus a margin" | *Level = 6-week average × 2 weeks × 2.8*. The 180% buffer is the smallest one that reached the target before the test |
| **Forecast (LightGBM)** | Many small decision trees; each one corrects the error of the previous ones | It learns sales in proportion to each product's recent level, from past sales, price and time of year. It is the average of 5 training runs, so the order does not depend on the randomness of a single one |
| **Model order** | More buffer for the unpredictable, less for the stable | *Level = 0.95 quantile of 2-week sales*. *Order = level − stock − what is on its way* |

**How error is measured.** *WAPE = Σ |forecast − actual| / Σ actual*: how many units are missed per 100 sold.

![Forecast error by week](docs/img/prevision_error_en.png)

---

### Automated tests

| When | What runs |
|---|---|
| On every change | dbt, tests and comparisons on a [3% sample](tests/datos/README.md) |
| When a change can affect the cleaning | dbt and the comparisons on the full data |

Seven errors were introduced on purpose: the sample caught 4 and the full data caught all 7 ([details, in Spanish](docs/metodologia.md#15-tests-automáticos)).

### Also on Databricks

Cleaning and metrics also run on Databricks Free Edition, with the same dbt code and the full data. They finish in 2 min 26 s, and a test checks that 29 control figures match the DuckDB ones ([details, in Spanish](docs/metodologia.md#16-dbt-en-databricks)).

![Completed run on Databricks](docs/img/databricks_ejecucion.png)

It is a demonstration launched by hand: for this amount of data, DuckDB is enough.

### Assumptions

| Assumption | Value |
|---|---|
| Purchase cost | 50% of the sale price |
| Lead time | 1 week, with a separate 4-week test |
| Holding stock | 25% of its cost per year |
| Target | Nothing runs out in 95% of the weeks with sales |

The source of each one, and what happens if it is wrong, is in the [methodology](docs/metodologia.md#supuestos-del-pedido) (in Spanish).

---

### Running it

Requires Python 3.13 and git. Set up the environment as shown in [Puesta en marcha](#puesta-en-marcha-windows) and run the commands in [Ejecución](#ejecución), in that order. The whole run takes about an hour, almost all of it in the nine steps that train the model.

### Roadmap

| Stage | Status |
|---|---|
| 1.1 Data and feasibility | ✅ |
| 1.2 dbt and cleaning | ✅ |
| 1.3 Metrics and quality | ✅ |
| 1.4 Forecast and order | ✅ |
| 1.5 Automated tests | ✅ |
| 1.6 dbt on Databricks | ✅ |
| 1.7 First release | ✅ |
| 2.1 Assistant queries | ✅ |
| 2.2b New products | ✅ |
| 2.2 to 2.7 Web app with the order, assistant and weekly alert | Pending |

### Limitations

- **Only one autumn:** the test covers 12 peak-season weeks and does not represent a full year.
- **Sales, not demand:** if the shop ran out of a product, the data does not say so.
- **Assumed costs:** the financial result changes if the real ones are different.
- **Exceptional orders:** those of 500 units or more are left out, except for products that receive them often.

### Data

Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

This project cleans and adapts the data. The original file is not included, only a 3% sample without customer identifiers for the tests.

### Tech stack

Python 3.13 · SQL · dbt · DuckDB · Databricks · pandas · LightGBM · pytest · GitHub Actions

### License

Source available under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): you can read, try and modify it for noncommercial purposes (study, research, personal projects).

**Commercial use requires a separate license**, including internal use within a company or providing a service to a client. If you are interested, contact me through my [GitHub profile](https://github.com/SergioGM08).

The license covers this project's code and documentation. The Online Retail II data, including the sample, remains under CC BY 4.0, and third-party libraries keep their own terms.
