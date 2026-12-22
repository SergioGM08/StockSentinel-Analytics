"""Aplica los criterios de limpieza y cuenta los productos con venta regular.

Los criterios se explican en el registro de decisiones de docs/metodologia.md.
"""
import json
from collections import Counter
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
COLUMNAS = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Country"]
INICIO_PRUEBA = pd.Timestamp("2011-09-12")
FIN_PRUEBA = pd.Timestamp("2011-12-05")  # no incluido
PRIMERA_SEMANA = pd.Timestamp("2009-11-30")
TOPE_UNIDADES = 500
MESES_HABITUAL = 6
UMBRAL_REGULAR = 0.75
SEMANAS_HISTORIA = 53
VECES_PRECIO_IMPOSIBLE = 50
MINIMO_PRODUCTOS = 200


def quitar_repeticiones(datos):
    """D-1 y D-2: tramo que repiten las dos hojas y copias exactas."""
    primera = sorted(datos.hoja.unique())[0]
    sin_solape = datos[~((datos.hoja == primera) & (datos.InvoiceDate >= "2010-12-01"))]
    return sin_solape, sin_solape[~sin_solape.duplicated(COLUMNAS)]


def solo_productos(datos):
    """D-3: códigos de cinco cifras con letras opcionales."""
    codigo = datos.StockCode.str.strip().str.upper()
    es_producto = codigo.str.match(r"^\d{5}[A-Z]*$")
    return datos.assign(codigo=codigo)[es_producto].copy()


def es_otro_producto(datos):
    """D-12: la cesta de 60 piezas (649,50) comparte código con la pequeña (5,95)."""
    return (datos.codigo == "22502") & datos.Description.str.contains("60 PIECES", na=False)


def semana(fechas):
    return fechas.dt.to_period("W-SUN").dt.start_time


def contenido_facturas(datos):
    """{factura: (país y líneas, fecha, número de líneas)}"""
    lineas = {}
    for factura, pais, *linea in zip(
        datos.Invoice, datos.Country, datos.codigo, datos.Quantity.abs(), datos.Price
    ):
        lineas.setdefault((factura, pais), Counter())[tuple(linea)] += 1
    fechas = datos.groupby("Invoice").InvoiceDate.min().to_dict()
    return {
        f: ((p, frozenset(c.items())), fechas[f], sum(c.values())) for (f, p), c in lineas.items()
    }


def facturas_anuladas(ventas, cancelaciones):
    """Parejas (venta, cancelación) en las que se canceló la factura entera."""
    por_contenido = {}
    for factura, (clave, fecha, n) in contenido_facturas(ventas).items():
        if n >= 2:
            por_contenido.setdefault(clave, []).append((fecha, factura))
    parejas, usadas = [], set()
    canceladas = sorted(contenido_facturas(cancelaciones).items(), key=lambda x: x[1][1])
    for factura, (clave, fecha, _) in canceladas:
        previas = [x for x in por_contenido.get(clave, []) if x[0] <= fecha and x[1] not in usadas]
        if previas:
            venta = max(previas)[1]
            usadas.add(venta)
            parejas.append((venta, factura))
    return parejas


def ventas_anuladas(ventas, cancelaciones):
    """D-4: ventas que se tratan como error. Devuelve {índice de la venta: motivo}."""
    parejas = facturas_anuladas(ventas, cancelaciones)
    enteras = ventas[ventas.Invoice.isin([v for v, _ in parejas])]
    motivos = dict.fromkeys(enteras.index, "factura entera")
    resto = cancelaciones[~cancelaciones.Invoice.isin([c for _, c in parejas])]

    # Semana normal: mediana de unidades en semanas con venta, solo con datos previos a la prueba.
    previas = ventas[ventas.InvoiceDate < INICIO_PRUEBA]
    normal = previas.groupby(["codigo", "semana"]).Quantity.sum().groupby("codigo").median().to_dict()

    # Orden estable: si dos ventas son idénticas, se quita la última línea, igual que en dbt.
    candidatas = {}
    v = ventas[~ventas.index.isin(enteras.index)].sort_values("InvoiceDate", kind="stable")
    for i, fecha, *clave in zip(v.index, v.InvoiceDate, v.codigo, v.Quantity, v.Country, v.Price):
        candidatas.setdefault(tuple(clave), []).append((fecha, i))
    usadas = set()
    r = resto.sort_values("InvoiceDate", kind="stable")
    for fecha, codigo, cantidad, pais, precio in zip(
        r.InvoiceDate, r.codigo, -r.Quantity, r.Country, r.Price
    ):
        for fecha_venta, i in reversed(candidatas.get((codigo, cantidad, pais, precio), [])):
            if fecha_venta <= fecha and i not in usadas:
                usadas.add(i)
                if fecha - fecha_venta <= pd.Timedelta(days=1):
                    motivos[i] = "hasta un día"
                elif cantidad >= normal.get(codigo, float("inf")):
                    motivos[i] = "tardía y grande"
                break
    return motivos


def unir_pedidos_en_dos_lineas(ventas, productos):
    """D-14: pedidos con las unidades a precio 0 en una línea y el importe total en otra.

    Devuelve las ventas corregidas y cuántos pedidos se han unido y cuántos se han quitado por no
    saber sus unidades.
    """
    habitual = ventas.groupby("codigo").Price.transform("median")
    con_importe = ventas[ventas.Price >= VECES_PRECIO_IMPOSIBLE * habitual]
    a_cero = productos[(productos.Price == 0) & (productos.Quantity > 0)]
    unidades = a_cero.set_index(["Invoice", "codigo"]).Quantity
    corregidas, sin_unidades = ventas.copy(), []
    corregidas["Price"] = corregidas.Price.astype(float)
    for i, linea in con_importe.iterrows():
        if (linea.Invoice, linea.codigo) in unidades.index:
            reales = unidades.loc[[(linea.Invoice, linea.codigo)]].item()
            corregidas.loc[i, "Price"] = linea.Quantity * linea.Price / reales
            corregidas.loc[i, "Quantity"] = reales
        else:
            sin_unidades.append(i)
    conteo = {"unidos": len(con_importe) - len(sin_unidades), "excluidos": len(sin_unidades)}
    return corregidas.drop(index=sin_unidades), conteo


def productos_con_grandes_habituales(ventas):
    """D-5: productos con líneas grandes en varios meses distintos antes de la prueba."""
    grandes = ventas[(ventas.Quantity >= TOPE_UNIDADES) & (ventas.InvoiceDate < INICIO_PRUEBA)]
    meses = grandes.InvoiceDate.dt.to_period("M").groupby(grandes.codigo).nunique()
    return meses.index[meses >= MESES_HABITUAL]


def productos_regulares(ventas):
    """D-6 y D-7: medido solo con semanas anteriores a la prueba."""
    semanas = pd.date_range(PRIMERA_SEMANA, INICIO_PRUEBA, freq="7D", inclusive="left")
    previas = ventas[ventas.InvoiceDate < INICIO_PRUEBA]
    con_venta = previas.groupby(["codigo", "semana"]).size().unstack(fill_value=0)
    con_venta = con_venta.reindex(columns=semanas, fill_value=0) > 0
    historia = len(semanas) - con_venta.values.argmax(axis=1)
    proporcion = con_venta.values.sum(axis=1) / historia
    return con_venta.index[(proporcion >= UMBRAL_REGULAR) & (historia >= SEMANAS_HISTORIA)]


def analizar(datos):
    res = {"lineas_originales": len(datos)}
    sin_solape, unicas = quitar_repeticiones(datos)
    res["repetidas_entre_hojas"] = len(datos) - len(sin_solape)
    res["copias_exactas"] = len(sin_solape) - len(unicas)
    productos = solo_productos(unicas)
    res["codigos_no_producto"] = len(unicas) - len(productos)
    productos["semana"] = semana(productos.InvoiceDate)

    es_cancelacion = productos.Invoice.str.startswith("C")
    otro_producto = ~es_cancelacion & es_otro_producto(productos)
    es_venta = ~es_cancelacion & ~otro_producto & (productos.Quantity > 0) & (productos.Price > 0)
    cancelaciones = productos[es_cancelacion & (productos.Quantity < 0)]
    ventas = productos[es_venta]
    res["lineas_cancelacion"] = int(es_cancelacion.sum())
    res["otro_producto_mismo_codigo"] = int(otro_producto.sum())
    res["otras_no_venta"] = int((~es_cancelacion & ~otro_producto & ~es_venta).sum())
    res["lineas_venta"] = len(ventas)
    ventas, res["pedidos_en_dos_lineas"] = unir_pedidos_en_dos_lineas(ventas, productos)

    motivos = pd.Series(ventas_anuladas(ventas, cancelaciones), dtype=object)
    unidades = ventas.Quantity.reindex(motivos.index).groupby(motivos).agg(["size", "sum"])
    res["ventas_anuladas"] = {
        m: {"lineas": int(f["size"]), "unidades": int(f["sum"])} for m, f in unidades.iterrows()
    }
    limpias = ventas.drop(index=motivos.index)
    grandes = limpias.Quantity >= TOPE_UNIDADES
    habituales = productos_con_grandes_habituales(limpias)
    conservar = grandes & limpias.codigo.isin(habituales)
    excluir = grandes & ~conservar
    res["productos_con_grandes_habituales"] = len(habituales)
    for nombre, filtro in {"conservadas": conservar, "excluidas": excluir}.items():
        res[f"lineas_grandes_{nombre}"] = {
            "lineas": int(filtro.sum()),
            "unidades": int(limpias[filtro].Quantity.sum()),
        }
    limpias = limpias[~excluir]
    res["demanda"] = {"lineas": len(limpias), "unidades": int(limpias.Quantity.sum())}

    regulares = productos_regulares(limpias)
    prueba = limpias[limpias.InvoiceDate.between(INICIO_PRUEBA, FIN_PRUEBA, inclusive="left")]
    importe = prueba.Quantity * prueba.Price
    res["productos_regulares"] = len(regulares)
    res["porcentaje_importe_prueba"] = float(
        round(100 * importe[prueba.codigo.isin(regulares)].sum() / importe.sum(), 1)
    )
    res["viable"] = len(regulares) >= MINIMO_PRODUCTOS
    return res, ventas, motivos


def main():
    datos = pd.read_parquet(RAIZ / "data" / "ventas_originales.parquet")
    res, _, _ = analizar(datos)
    texto = json.dumps(res, ensure_ascii=False, indent=2)
    (RAIZ / "resultados").mkdir(exist_ok=True)
    (RAIZ / "resultados" / "viabilidad.json").write_text(texto + "\n", encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
