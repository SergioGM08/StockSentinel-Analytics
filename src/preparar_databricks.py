"""Prepara lo que necesita la ejecución en Databricks.

- data/databricks/ventas_originales.parquet: los datos que se suben a mano, con linea_id.
- dbt/seeds/huella_duckdb.csv: las cifras de control que Databricks debe repetir.

Requiere los datos completos y haber ejecutado antes `dbt build`.
"""
import duckdb
import pandas as pd

import viabilidad as v

SUBIDA = v.RAIZ / "data" / "databricks" / "ventas_originales.parquet"
HUELLA = v.RAIZ / "dbt" / "seeds" / "huella_duckdb.csv"


def main():
    datos = pd.read_parquet(v.RAIZ / "data" / "ventas_originales.parquet")
    datos = datos.rename_axis("linea_id").reset_index()
    # Databricks no lista las fechas sin zona horaria entre los tipos que admite al subir un archivo.
    datos["InvoiceDate"] = datos.InvoiceDate.dt.tz_localize("UTC")
    SUBIDA.parent.mkdir(parents=True, exist_ok=True)
    datos.to_parquet(SUBIDA, index=False)
    print(f"{len(datos):,} líneas guardadas en {SUBIDA}")

    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        filas = con.sql("select tabla, medida, valor from huella_resultados order by all").fetchall()
    lineas = ["tabla,medida,valor", *(f"{t},{m},{x:.4f}" for t, m, x in filas)]
    HUELLA.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(filas)} cifras de control guardadas en {HUELLA}")


if __name__ == "__main__":
    main()
