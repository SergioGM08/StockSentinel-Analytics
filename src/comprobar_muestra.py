"""Comprueba que la muestra sirve para probar: contiene todos los casos y la previsión funciona.

Sin esto, los tests podrían salir en verde solo porque a la muestra le falta el caso que vigilan.
Requiere haber ejecutado antes `dbt build` con la muestra.
"""
import sys

import duckdb
import yaml

import prevision as p
import viabilidad as v


def motivos_definidos():
    """Los motivos de exclusión que acepta dbt/models/marts/_marts.yml."""
    texto = (v.RAIZ / "dbt" / "models" / "marts" / "_marts.yml").read_text(encoding="utf-8")
    modelos = {m["name"]: m for m in yaml.safe_load(texto)["models"]}
    columnas = {c["name"]: c for c in modelos["exclusiones"]["columns"]}
    for test in columnas["motivo"]["data_tests"]:
        if isinstance(test, dict) and "accepted_values" in test:
            return set(test["accepted_values"]["arguments"]["values"])
    raise ValueError("No se encuentra la lista de motivos en _marts.yml")


def main():
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        conteo = dict(con.sql("select motivo, count(*) from exclusiones group by 1").fetchall())
    faltan = motivos_definidos() - set(conteo)
    print(f"Motivos de exclusión con algún caso: {len(conteo)}. Faltan: {sorted(faltan) or 'ninguno'}")
    if faltan:
        sys.exit("La muestra no tiene casos de todos los motivos")

    # Se usa la última semana anterior a la prueba. Solo se mira que haya previsión, no su error.
    ventas = p.cargar(v.INICIO_PRUEBA)
    prevision = p.prever(ventas, 1, [ventas.unidades.index[-1]])
    print(f"Productos regulares con previsión: {int(prevision.notna().sum().sum())}")
    if prevision.empty or prevision.isna().any().any():
        sys.exit("Hay productos regulares sin previsión")


if __name__ == "__main__":
    main()
