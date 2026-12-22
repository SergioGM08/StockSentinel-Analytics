"""Calcula lo que las consultas del asistente necesitan y la primera entrega no guardaba.

Usa el mismo modelo, sin cambiar nada (D-18 y D-29), y escribe dos tablas en resultados/:
  - previsiones_prueba.parquet: ventas recientes y varios cuantiles por lunes y producto;
  - fiabilidad_producto.parquet: cuánto falló cada producto en las semanas anteriores a la prueba.
Requiere haber ejecutado antes `dbt build` y src/examen_final.py. Tarda unos 5 minutos.
"""
import numpy as np
import pandas as pd

import pedido as d
import prevision as p
import viabilidad as v
from validar_modelos import SEMANAS_VALIDACION

RESULTADOS = v.RAIZ / "resultados"
CUANTILES = {1: [0.5, 0.8, 0.95], 2: [0.5, 0.65, 0.8, 0.9, 0.95]}


def nombre(horizonte, cuantil):
    return f"p{round(100 * cuantil)}_{horizonte}s"


def previsiones(ventas, lunes):
    columnas = {"media_6": p.media_previa(ventas.unidades, p.SEMANAS_MEDIA).loc[lunes]}
    for horizonte, cuantiles in CUANTILES.items():
        for q in cuantiles:
            columnas[nombre(horizonte, q)] = p.prever(ventas, horizonte, lunes, cuantil=q)
    tabla = pd.concat({c: t.stack() for c, t in columnas.items()}, axis=1).reset_index()
    tabla.columns = ["semana", "codigo_producto", *columnas]
    return tabla


def ordenar_cuantiles(tabla):
    """Cada cuantil se entrena por separado y alguno puede superar al siguiente. Se recorta."""
    tabla = tabla.copy()
    for horizonte, cuantiles in CUANTILES.items():
        c = [nombre(horizonte, q) for q in cuantiles]
        tabla[c] = np.minimum.accumulate(tabla[c].to_numpy()[:, ::-1], axis=1)[:, ::-1]
    return tabla


def fiabilidad(ventas):
    """Error de cada producto a dos semanas, el plazo que cubre un pedido, antes de la prueba."""
    lunes = list(ventas.unidades.index[-SEMANAS_VALIDACION:-1])
    real = p.ventas_siguientes(ventas.unidades, 2).loc[lunes]
    prevision = p.prever(ventas, 2, lunes)
    tabla = pd.DataFrame(
        {
            "desvio": (real - prevision).abs().sum(),
            "vendido": real.sum(),
            "semanas_evaluadas": len(lunes),
        }
    )
    return tabla.rename_axis("codigo_producto").reset_index()


def main():
    ventas = p.cargar(hasta=v.FIN_PRUEBA)
    lunes = list(ventas.unidades.index[ventas.unidades.index >= v.INICIO_PRUEBA])
    bruta = previsiones(ventas, lunes)

    # El nivel de stock recalculado debe ser el mismo que se publicó en la primera entrega.
    pedidos = pd.read_parquet(RESULTADOS / "pedidos_prueba.parquet")
    juntas = pedidos.merge(bruta, on=["semana", "codigo_producto"], validate="one_to_one")
    nivel = np.ceil(juntas[nombre(2, d.CUANTIL_ELEGIDO)] - 1e-9).astype(int)
    if len(juntas) != len(pedidos) or (nivel != juntas.objetivo_modelo).any():
        raise SystemExit("Las previsiones no coinciden con resultados/pedidos_prueba.parquet")

    tabla = ordenar_cuantiles(bruta)
    c = tabla.columns[2:]
    print("Celdas recortadas por cuantil:", (tabla[c] != bruta[c]).sum().to_dict())
    tabla[c] = tabla[c].round(2)
    tabla.to_parquet(RESULTADOS / "previsiones_prueba.parquet", index=False)

    antes = fiabilidad(p.cargar(hasta=v.INICIO_PRUEBA))
    antes["desvio"] = antes.desvio.round(2)
    antes.to_parquet(RESULTADOS / "fiabilidad_producto.parquet", index=False)
    print(f"{len(tabla):,} filas de previsión y {len(antes)} productos con fiabilidad")


if __name__ == "__main__":
    main()
