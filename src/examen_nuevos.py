"""Resultado de los productos nuevos en las 12 semanas de prueba, aparte de los regulares.

El método y los parámetros se fijaron antes con src/validar_nuevos.py. Escribe en resultados/:
  - examen_nuevos.json: error, pedido simulado y cobertura;
  - pedidos_nuevos.parquet y previsiones_nuevos.parquet, con las mismas columnas que las tablas de
    los regulares.
Requiere haber ejecutado antes `dbt build`.
"""
import json

import pandas as pd

import pedido as d
import prevision as p
import productos_nuevos as n
import viabilidad as v
from examen_final import RESULTADOS, detallar_pedidos, medir_prevision
from preparar_consultas import CUANTILES, nombre, ordenar_cuantiles


def cobertura(ventas, periodo):
    """Parte de las ventas de la prueba, en importe, que suma cada grupo."""
    importe = (ventas.unidades * ventas.precio).loc[periodo.lunes].sum()
    total = importe.sum()
    return {
        "regulares": float(importe[periodo.regulares.unidades.columns].sum() / total),
        "nuevos": float(importe[periodo.nuevos.unidades.columns].sum() / total),
    }


def examen_prevision(nuevos, lunes, horizonte, prevision):
    lunes = lunes[: len(lunes) - horizonte + 1]
    return medir_prevision(
        p.ventas_siguientes(nuevos.unidades, horizonte).loc[lunes],
        p.media_previa(nuevos.unidades, p.SEMANAS_MEDIA).loc[lunes] * horizonte,
        prevision[horizonte, 0.5].loc[lunes],
        prevision[horizonte, n.CUANTIL_ELEGIDO].loc[lunes],
    )


def tabla_previsiones(nuevos, lunes, prevision):
    columnas = {"media_6": p.media_previa(nuevos.unidades, p.SEMANAS_MEDIA).loc[lunes]}
    columnas |= {nombre(h, q): prevision[h, q] for h, qs in CUANTILES.items() for q in qs}
    tabla = pd.concat({c: t.stack() for c, t in columnas.items()}, axis=1).reset_index()
    tabla.columns = ["semana", "codigo_producto", *columnas]
    return ordenar_cuantiles(tabla).round(dict.fromkeys(columnas, 2))


def main():
    ventas = p.cargar(hasta=v.FIN_PRUEBA, solo_regulares=False)
    periodo = n.preparar(ventas, v.INICIO_PRUEBA)
    nuevos, lunes, precio = periodo.nuevos, periodo.lunes, periodo.precio
    plazo = d.PLAZO + 1
    pares = {(h, q) for h, qs in CUANTILES.items() for q in qs} | {(plazo, q) for q in d.CUANTILES}
    prevision = {(h, q): n.prever(periodo, h, q) for h, q in sorted(pares)}

    niveles = {
        "regla": d.niveles_regla(nuevos, lunes),
        "modelo": {q: prevision[plazo, q] for q in d.CUANTILES},
    }
    demanda = nuevos.unidades.loc[lunes]
    curva = {
        f: {c: d.resumir(d.simular(demanda, s), precio) for c, s in tabla.items()}
        for f, tabla in niveles.items()
    }
    elegidos = {"regla": n.COLCHON_ELEGIDO, "modelo": n.CUANTIL_ELEGIDO}
    resultado = {
        "productos": nuevos.unidades.shape[1],
        "cobertura": cobertura(ventas, periodo),
        "prevision_1_semana": examen_prevision(nuevos, lunes, 1, prevision),
        "prevision_2_semanas": examen_prevision(nuevos, lunes, 2, prevision),
        "pedido_simulado": {f: curva[f][c] | {"parametro": c} for f, c in elegidos.items()},
        "stock_a_igualdad": {
            f"{medida}_{valor}": {f: d.stock_a_igualdad(curva[f], medida, valor) for f in curva}
            for medida in ("servicio", "unidades_servidas")
            for valor in (0.90, 0.925, 0.95)
        },
        "curvas": {f: {str(c): r for c, r in curva[f].items()} for f in curva},
    }
    texto = json.dumps(resultado, ensure_ascii=False, indent=2)
    (RESULTADOS / "examen_nuevos.json").write_text(texto + "\n", encoding="utf-8")
    pedidos = detallar_pedidos(
        nuevos, lunes, precio, niveles["regla"][n.COLCHON_ELEGIDO],
        niveles["modelo"][n.CUANTIL_ELEGIDO], prevision[plazo, 0.5],
    )
    pedidos.to_parquet(RESULTADOS / "pedidos_nuevos.parquet", index=False)
    tabla_previsiones(nuevos, lunes, prevision).to_parquet(
        RESULTADOS / "previsiones_nuevos.parquet", index=False
    )
    print(json.dumps({c: r for c, r in resultado.items() if c != "curvas"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
