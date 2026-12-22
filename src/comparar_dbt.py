"""Comprueba, línea a línea, que dbt da el mismo resultado que src/viabilidad.py.

Hay ventas idénticas en producto, cantidad, minuto, precio y país, pero de facturas distintas. Si solo
se canceló una, da igual cuál se quite: esos intercambios se cuentan aparte y no son un error.
Termina con error si hay cualquier otra diferencia. Requiere haber ejecutado antes `dbt build`.
"""
import sys

import duckdb
import pandas as pd

import viabilidad as v

MOTIVOS = {
    "factura entera": "factura cancelada entera",
    "hasta un día": "cancelada en un día",
    "tardía y grande": "cancelación tardía y grande",
}


def resultado_python():
    datos = pd.read_parquet(v.RAIZ / "data" / "ventas_originales.parquet")
    _, ventas, motivos = v.analizar(datos)
    limpias = ventas.drop(index=motivos.index)
    habituales = v.productos_con_grandes_habituales(limpias)
    excepcional = (limpias.Quantity >= v.TOPE_UNIDADES) & ~limpias.codigo.isin(habituales)
    demanda = limpias[~excepcional]
    destino = pd.concat(
        [
            motivos.map(MOTIVOS),
            pd.Series("pedido grande excepcional", index=limpias.index[excepcional]),
            pd.Series("demanda", index=demanda.index),
        ]
    )
    return destino, demanda, set(v.productos_regulares(demanda))


def resultado_dbt():
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        lineas = con.sql(
            "select linea_id, coalesce(motivo, 'demanda') as destino, "
            "codigo_producto, cantidad, fecha_hora, precio, pais from int_lineas_con_motivo"
        ).df().set_index("linea_id")
        semanal = con.sql(
            "select codigo_producto, d.semana, sum(cantidad)::bigint as unidades "
            "from fct_ventas join dim_fecha as d using (fecha) group by all"
        ).df()
        regulares = con.sql("select codigo_producto from dim_producto where es_regular").fetchall()
    return lineas, semanal, {r[0] for r in regulares}


def main():
    destino_py, demanda_py, regulares_py = resultado_python()
    lineas, semanal, regulares = resultado_dbt()

    # Las líneas que Python descarta antes de llegar a ventas deben estar excluidas en dbt.
    esperado = destino_py.reindex(lineas.index)
    destinos_venta = [*MOTIVOS.values(), "pedido grande excepcional", "demanda"]
    en_ventas = lineas.destino.isin(destinos_venta) | esperado.notna()
    distintas = lineas[(lineas.destino != esperado) & en_ventas].assign(esperado=esperado)
    iguales = distintas.groupby(["codigo_producto", "cantidad", "fecha_hora", "precio", "pais"])
    errores = sum(
        len(g) for _, g in iguales
        if sorted(g.destino) != sorted(g.esperado.fillna("fuera de ventas"))
    )

    semanal_py = demanda_py.groupby(["codigo", "semana"]).Quantity.sum()
    semanal_dbt = semanal.set_index(["codigo_producto", "semana"]).unidades
    semanal_dbt.index = semanal_dbt.index.set_names(["codigo", "semana"])
    semanas_distintas = int((semanal_py.sub(semanal_dbt, fill_value=0) != 0).sum())

    print(f"Líneas comparadas: {len(lineas):,}. Con distinto destino: {errores}")
    print(f"Líneas idénticas intercambiadas entre facturas: {len(distintas) - errores}")
    print(f"Pares producto-semana: {len(semanal_py):,}. Con distintas unidades: {semanas_distintas}")
    print(f"Productos regulares: {len(regulares)}. Distintos: {len(regulares ^ regulares_py)}")
    if errores or semanas_distintas or regulares != regulares_py:
        sys.exit("dbt y Python no coinciden")


if __name__ == "__main__":
    main()
