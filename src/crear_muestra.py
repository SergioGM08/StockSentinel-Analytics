"""Crea la muestra pequeña con la que GitHub ejecuta los tests: tests/datos/muestra.parquet.

Guarda la historia completa de unos pocos productos: los que tienen casos difíciles de limpiar y uno
de cada 40 de los regulares. Requiere los datos completos y haber ejecutado antes `dbt build`.
"""
import duckdb
import pandas as pd

import viabilidad as v

DESTINO = v.RAIZ / "tests" / "datos" / "muestra.parquet"
CADA = 40
CASOS = {
    "22502": "cesta de 60 piezas con el mismo código (D-12)",
    "84016": "pedidos en dos líneas, con y sin la línea de unidades (D-14)",
    "84033": "pedido en dos líneas (D-14)",
    "79191C": "cancelaciones tardías y grandes (D-4)",
    "22138": "facturas canceladas enteras y cancelaciones en un día (D-4)",
    "21915": "facturas canceladas enteras y pedidos grandes habituales (D-4 y D-5)",
    "22109": "venta suelta y factura cancelada entera con las mismas unidades (D-4)",
    "21955": "la otra línea de esa factura; sin ella no se reconocería como entera (D-4)",
    "85123A": "ventas idénticas con una sola cancelada y cambio de nombre (D-4 y D-10)",
    "84598": "pedidos grandes excepcionales (D-5)",
    "DCGS0058": "producto con código DCGS (D-11)",
    "BANK CHARGES": "código que no es producto (D-3)",
}


def main():
    datos = pd.read_parquet(v.RAIZ / "data" / "ventas_originales.parquet")
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        regulares = con.sql(
            "select codigo_producto from dim_producto where es_regular order by 1"
        ).df().codigo_producto
    elegidos = {*CASOS, *regulares[::CADA]}
    codigo = datos.StockCode.str.strip().str.upper()
    muestra = datos[codigo.isin(elegidos)].reset_index(drop=True)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    muestra.to_parquet(DESTINO, compression="zstd")
    print(f"{len(muestra):,} líneas de {len(elegidos)} códigos guardadas en {DESTINO}")


if __name__ == "__main__":
    main()
