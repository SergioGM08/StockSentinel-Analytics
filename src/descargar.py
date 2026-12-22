"""Descarga Online Retail II (UCI) y lo guarda en data/ sin el identificador de cliente."""
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
DESTINO = Path(__file__).resolve().parents[1] / "data" / "ventas_originales.parquet"


def main():
    with urllib.request.urlopen(URL, timeout=120) as respuesta:
        contenido = respuesta.read()
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        excel = io.BytesIO(z.read("online_retail_II.xlsx"))
    texto = {"Invoice": str, "StockCode": str, "Description": str}
    hojas = pd.read_excel(excel, sheet_name=None, dtype=texto)
    datos = pd.concat([d.assign(hoja=n) for n, d in hojas.items()], ignore_index=True)
    # El identificador de cliente se elimina antes de guardar nada en disco.
    datos = datos.drop(columns="Customer ID")
    DESTINO.parent.mkdir(exist_ok=True)
    datos.to_parquet(DESTINO)
    print(f"{len(datos):,} líneas guardadas en {DESTINO}")


if __name__ == "__main__":
    main()
