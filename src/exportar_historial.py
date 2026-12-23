"""Guarda las ventas por semana de cada producto que dibuja la web, desde 12 semanas antes de la prueba.

Requiere haber ejecutado antes `dbt build` y src/examen_final.py. No entrena nada: tarda segundos.
"""
import pandas as pd

import prevision as p
import viabilidad as v

RESULTADOS = v.RAIZ / "resultados"
SEMANAS_ANTES = 12


def main():
    ventas = p.cargar(hasta=v.FIN_PRUEBA).unidades
    desde = pd.Timestamp(v.INICIO_PRUEBA) - pd.Timedelta(weeks=SEMANAS_ANTES)
    tabla = ventas.loc[desde:].fillna(0).astype(int).stack().rename("unidades").reset_index()
    tabla.columns = ["semana", "codigo_producto", "unidades"]

    # En las semanas de la prueba tienen que ser las mismas ventas que usó la simulación.
    pedidos = pd.read_parquet(RESULTADOS / "pedidos_prueba.parquet")
    juntas = pedidos.merge(tabla, on=["semana", "codigo_producto"], validate="one_to_one")
    if len(juntas) != len(pedidos) or (juntas.unidades != juntas.ventas_reales).any():
        raise SystemExit("Las ventas no coinciden con resultados/pedidos_prueba.parquet")

    tabla.to_parquet(RESULTADOS / "historial_ventas.parquet", index=False)
    print(f"{len(tabla):,} filas, {tabla.semana.nunique()} semanas desde {tabla.semana.min():%Y-%m-%d}")


if __name__ == "__main__":
    main()
