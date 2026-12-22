"""Repite las métricas en pandas y comprueba que coinciden con las de dbt.

Parte del archivo original y de src/viabilidad.py, sin leer ninguna tabla intermedia de dbt.
Termina con error si hay alguna diferencia. Requiere haber ejecutado antes `dbt build`.
"""
import sys

import duckdb
import numpy as np
import pandas as pd

import viabilidad as v
from comparar_dbt import resultado_python

SEMANAS_MEDIA = 6
SEMANAS_ANIO = 52
CORTE_A, CORTE_B = 0.80, 0.95
TOLERANCIA = 1e-6


def metricas_tienda(ventas):
    semanas = pd.date_range(v.PRIMERA_SEMANA, v.FIN_PRUEBA, freq="7D", inclusive="left")
    por_semana = ventas.groupby("semana")
    tabla = pd.DataFrame(
        {
            "unidades": por_semana.Quantity.sum(),
            "importe": por_semana.importe.sum(),
            "facturas": por_semana.Invoice.nunique(),
            "productos_vendidos": por_semana.codigo.nunique(),
        }
    ).reindex(semanas, fill_value=0)
    tabla["abierta"] = tabla.unidades > 0
    tabla["importe_por_factura"] = tabla.importe / tabla.facturas.replace(0, np.nan)
    return tabla.rename_axis("semana")


def matriz(ventas, columna, abiertas, como="sum"):
    """Semanas en filas y productos en columnas. Vacío antes de la primera venta."""
    tabla = ventas.pivot_table(index="semana", columns="codigo", values=columna, aggfunc=como)
    tabla = tabla.reindex(abiertas)
    ya_se_vende = tabla.notna().cummax()
    return tabla.fillna(0).where(ya_se_vende)


def metricas_producto_semana(ventas, abiertas):
    unidades = matriz(ventas, "Quantity", abiertas)
    tablas = {
        "unidades": unidades,
        "importe": matriz(ventas, "importe", abiertas),
        "facturas": matriz(ventas, "Invoice", abiertas, "nunique"),
        "venta_media_previa": unidades.rolling(SEMANAS_MEDIA).mean().shift(1),
        "unidades_anio_anterior": unidades.shift(freq=f"{7 * SEMANAS_ANIO}D").reindex(abiertas),
    }
    largas = {n: t.rename_axis("semana").unstack() for n, t in tablas.items()}
    largo = pd.DataFrame(largas).dropna(subset="unidades")
    return largo.rename_axis(["codigo_producto", "semana"])


def metricas_producto(ventas, abiertas, regulares):
    inicio = v.INICIO_PRUEBA - pd.Timedelta(weeks=SEMANAS_ANIO)
    en_anio = (abiertas >= inicio) & (abiertas < v.INICIO_PRUEBA)
    unidades = matriz(ventas, "Quantity", abiertas)[en_anio]
    importe = matriz(ventas, "importe", abiertas)[en_anio].sum()
    tabla = pd.DataFrame(
        {
            "unidades": unidades.sum(),
            "importe": importe,
            "precio_medio": importe / unidades.sum(),
            "proporcion_semanas_con_venta": (unidades > 0).sum() / unidades.notna().sum(),
            "venta_media": unidades.tail(SEMANAS_MEDIA).mean(skipna=False),
            "variabilidad": unidades.std() / unidades.mean(),
        }
    )
    tabla = tabla[tabla.unidades > 0].rename_axis("codigo_producto").reset_index()
    tabla = tabla.sort_values(["importe", "codigo_producto"], ascending=[False, True])
    anterior = (tabla.importe.cumsum() - tabla.importe) / tabla.importe.sum()
    tabla["clase_abc"] = np.select([anterior < CORTE_A, anterior < CORTE_B], ["A", "B"], "C")
    tabla["es_regular"] = tabla.codigo_producto.isin(regulares)
    return tabla.set_index("codigo_producto")


def diferencias(python, dbt):
    """Celdas distintas de cada columna, tras comprobar que las filas son las mismas."""
    if set(python.index) != set(dbt.index):
        return {"filas": len(python.index.symmetric_difference(dbt.index))}
    dbt = dbt.reindex(python.index)
    distintas = {}
    for columna in python:
        a, b = python[columna], dbt[columna]
        if pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a):
            a, b = a.astype(float), b.astype(float)
            iguales = np.isclose(a, b, rtol=TOLERANCIA, atol=TOLERANCIA, equal_nan=True)
        else:
            iguales = (a == b).to_numpy()
        distintas[columna] = int((~iguales).sum())
    return distintas


def main():
    _, demanda, regulares = resultado_python()
    ventas = demanda[demanda.InvoiceDate < v.FIN_PRUEBA].assign(
        importe=lambda d: d.Quantity * d.Price
    )
    tienda = metricas_tienda(ventas)
    abiertas = tienda.index[tienda.abierta]
    esperadas = {
        "metricas_tienda_semana": tienda,
        "metricas_producto_semana": metricas_producto_semana(ventas, abiertas),
        "metricas_producto": metricas_producto(ventas, abiertas, regulares),
    }

    fallos = 0
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        for nombre, python in esperadas.items():
            dbt = con.table(nombre).df().set_index(python.index.names)
            distintas = diferencias(python, dbt)
            fallos += sum(distintas.values())
            print(f"{nombre}: {len(python):,} filas, {len(python.columns)} columnas comparadas.")
            print(f"  Diferencias: {({c: n for c, n in distintas.items() if n}) or 'ninguna'}")
    if fallos:
        sys.exit("dbt y pandas no coinciden")


if __name__ == "__main__":
    main()
