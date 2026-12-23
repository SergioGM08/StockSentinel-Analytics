"""Datos, variables y modelos para prever las ventas de cada producto.

Cada lunes se prevé con lo vendido hasta el domingo anterior. Las semanas de cierre (D-15) no entran
en las medias. Requiere haber ejecutado antes `dbt build`.
"""
from dataclasses import dataclass

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import viabilidad as v

SEMANAS_MEDIA = 6
LIMITE = 3  # la subida del año anterior se recorta entre 1/3 y 3
PRIMER_LUNES = 13  # semanas abiertas de historia para poder calcular las variables
SEMILLAS = range(42, 47)  # se promedian 5 entrenamientos que solo cambian en el azar (D-29)


@dataclass
class Ventas:
    """Matrices [semana natural, producto]. Las semanas de cierre están vacías."""

    unidades: pd.DataFrame
    facturas: pd.DataFrame
    precio: pd.DataFrame
    navidad: np.ndarray
    nombres: pd.Series | None = None


def cargar(hasta, solo_regulares=True):
    """Lee las ventas sin ninguna semana posterior a `hasta` (no incluida)."""
    filtro = "es_regular" if solo_regulares else "true"
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        filas = con.execute(
            "select codigo_producto, semana, unidades, facturas, importe "
            "from metricas_producto_semana join dim_producto using (codigo_producto) "
            f"where {filtro} and semana < ? order by semana, codigo_producto",
            [pd.Timestamp(hasta).date()],
        ).df()
        nombres = con.sql(
            f"select codigo_producto, nombre from dim_producto where {filtro}"
        ).df().set_index("codigo_producto").nombre
    filas["semana"] = pd.to_datetime(filas.semana)
    # DuckDB suma en paralelo y el último decimal del importe cambia en cada ejecución. Sin
    # redondear, esa diferencia mínima basta para que LightGBM elija otros cortes (D-28).
    filas["importe"] = filas.importe.round(6)
    semanas = pd.date_range(filas.semana.min(), filas.semana.max(), freq="7D")
    tablas = {
        c: filas.pivot(index="semana", columns="codigo_producto", values=c)
        .reindex(semanas)
        .astype(float)
        for c in ["unidades", "facturas", "importe"]
    }
    precio = (tablas["importe"] / tablas["unidades"].where(tablas["unidades"] > 0)).ffill()
    navidad = nombres.reindex(precio.columns).str.contains("christmas|xmas", case=False)
    return Ventas(tablas["unidades"], tablas["facturas"], precio, navidad.to_numpy(float), nombres)


def media_previa(tabla, n, minimo=None):
    """Media de las n semanas abiertas anteriores a cada lunes, o de las que haya desde `minimo`."""
    abiertas = tabla.dropna(how="all")
    return abiertas.rolling(n, min_periods=minimo).mean().reindex(tabla.index).ffill().shift(1)


def ventas_siguientes(unidades, horizonte):
    """Unidades de las próximas `horizonte` semanas. Vacío si alguna es de cierre."""
    return sum(unidades.shift(-k) for k in range(horizonte))


def subida_anterior(unidades, horizonte):
    """Cuánto subieron las ventas hace un año al pasar por esta misma época.

    Devuelve la subida de cada producto y la de la suma de todos.
    """
    ancha = unidades.rolling(horizonte + 2, min_periods=1).mean().shift(-horizonte)
    antes = media_previa(unidades, SEMANAS_MEDIA)
    producto = ((ancha + 1) / (antes + 1)).shift(52)
    tienda = (ancha.sum(axis=1, min_count=1) / antes.sum(axis=1, min_count=1)).shift(52)
    return producto.clip(1 / LIMITE, LIMITE), tienda.clip(1 / LIMITE, LIMITE)


def variables(ventas, horizonte, minimo=None, tienda_ref=None):
    """Tabla con una fila por lunes y producto. Todo se conoce antes de ese lunes.

    Con `minimo`, las medias de 13 y 26 semanas se calculan con las que haya a partir de ese número.
    `tienda_ref` son las unidades con las que se mide la tienda; por defecto, las de `ventas`.
    """
    u = ventas.unidades
    tienda_ref = u if tienda_ref is None else tienda_ref
    medias = {n: media_previa(u, n, minimo if n > 6 else None) for n in (3, 6, 13, 26)}
    escala = (medias[6] + medias[13]) / 2 + 1
    abiertas = u.dropna(how="all")
    desviacion = abiertas.rolling(13, min_periods=minimo).std().reindex(u.index).ffill().shift(1)
    maximo = abiertas.rolling(6).max().reindex(u.index).ffill().shift(1)
    producto = subida_anterior(u, horizonte)[0]
    tienda = subida_anterior(tienda_ref, horizonte)[1]
    un_anio = ventas_siguientes(u, horizonte).shift(52) / horizonte
    precio = ventas.precio.shift(1)
    como_tabla = lambda serie: pd.DataFrame(  # noqa: E731
        np.repeat(serie.to_numpy(float)[:, None], u.shape[1], axis=1), u.index, u.columns
    )
    total = tienda_ref.sum(axis=1, min_count=1).to_frame()
    tabla = {
        "ultima": u.ffill().shift(1) / escala,
        **{f"media_{n}": m / escala for n, m in medias.items()},
        "nivel": np.log(escala),
        "desviacion_13": desviacion / escala,
        "maximo_6": maximo / escala,
        "semanas_sin_venta_13": media_previa((u == 0).where(u.notna()).astype(float), 13, minimo),
        "facturas_6": media_previa(ventas.facturas, 6),
        "facturas_3_sobre_13": media_previa(ventas.facturas, 3)
        / (media_previa(ventas.facturas, 13, minimo) + 0.1),
        "precio": np.log(precio),
        "precio_relativo": precio / precio.rolling(13, min_periods=1).mean(),
        "anio_anterior": un_anio / escala,
        "subida_producto": producto,
        "subida_tienda": como_tabla(tienda),
        "dinamica_tienda": como_tabla(
            (media_previa(total, 3) / media_previa(total, 13)).iloc[:, 0]
        ),
        "semana_del_anio": como_tabla(pd.Series(u.index.isocalendar().week.to_numpy(), u.index)),
        "navidad": pd.DataFrame(
            np.repeat(ventas.navidad[None, :], len(u), axis=0), u.index, u.columns
        ),
    }
    x = pd.DataFrame({c: t.to_numpy().ravel() for c, t in tabla.items()})
    x.index = pd.MultiIndex.from_product([u.index, u.columns], names=["semana", "producto"])
    return x, pd.Series(escala.to_numpy().ravel(), x.index)


def crear_modelo(cuantil, semilla, **cambios):
    opciones = {
        "objective": "quantile",
        "alpha": cuantil,
        "n_estimators": 300,
        "learning_rate": 0.03,
        "num_leaves": 15,
        "min_child_samples": 200,
        "subsample": 0.8,
        "subsample_freq": 1,
        "colsample_bytree": 0.7,
        "random_state": semilla,
        "deterministic": True,
        "force_row_wise": True,
        "n_jobs": 1,
        "verbose": -1,
    }
    return lgb.LGBMRegressor(**(opciones | cambios))


def entrenar_y_prever(
    x, escala, real, posible, horizonte, lunes, cuantil=0.5, cada=4, objetivo=None, **cambios
):
    """Entrena con las filas `posible` ya conocidas y prevé las de `objetivo` (todas por defecto).

    Las tablas llevan una fila por (semana, producto). Devuelve una matriz [semana, producto].
    """
    semana = x.index.get_level_values("semana")

    def prever_bloque(bloque, semilla):
        conocidas = posible & (semana <= bloque[0] - pd.Timedelta(weeks=horizonte))
        peso = escala[conocidas] * horizonte
        modelo = crear_modelo(cuantil, semilla, **cambios)
        modelo.fit(x[conocidas], real[conocidas] / peso, sample_weight=peso)
        actual = semana.isin(bloque) if objetivo is None else semana.isin(bloque) & objetivo
        prevision = modelo.predict(x[actual]) * escala[actual] * horizonte
        return prevision.clip(lower=0)

    bloques = [lunes[i : i + cada] for i in range(0, len(lunes), cada)]
    partes = Parallel(n_jobs=4, prefer="threads")(
        delayed(prever_bloque)(b, s) for s in SEMILLAS for b in bloques
    )
    n = len(bloques)
    por_semilla = [pd.concat(partes[i : i + n]) for i in range(0, len(partes), n)]
    return (sum(por_semilla) / len(por_semilla)).unstack("producto")


def casos_reales(ventas, horizonte, x, escala):
    """Venta real de cada fila de `x` y si sirve para entrenar."""
    real = pd.Series(ventas_siguientes(ventas.unidades, horizonte).to_numpy().ravel(), x.index)
    semana = x.index.get_level_values("semana")
    return real, real.notna() & escala.notna() & (semana >= ventas.unidades.index[PRIMER_LUNES])


def prever(ventas, horizonte, lunes, cuantil=0.5, cada=4, columnas=None, **cambios):
    """Previsión de las ventas de `horizonte` semanas para cada lunes de la lista.

    El modelo se vuelve a entrenar cada `cada` semanas, solo con ventas ya conocidas ese día.
    Aprende la venta en proporción al nivel reciente del producto y pesa cada caso por ese nivel,
    para que el error que minimiza sea el mismo que se mide, en unidades. El resultado es la media
    de un entrenamiento por semilla.
    """
    x, escala = variables(ventas, horizonte)
    if columnas is not None:
        x = x[columnas]
    real, posible = casos_reales(ventas, horizonte, x, escala)
    media = entrenar_y_prever(x, escala, real, posible, horizonte, lunes, cuantil, cada, **cambios)
    return media[ventas.unidades.columns]


def wape(real, prevision):
    """Unidades de desvío por cada unidad vendida."""
    if prevision.isna().any().any() or real.isna().any().any():
        raise ValueError("Hay casos sin previsión o sin venta: contarían como aciertos")
    return (real - prevision).abs().sum().sum() / real.sum().sum()
