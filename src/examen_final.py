"""Examen final: 12 semanas, del 12-9-2011 al 4-12-2011, que no se usaron para elegir nada.

El modelo y los parámetros del pedido se fijaron antes (src/validar_modelos.py y
src/calibrar_pedido.py). Escribe resultados/examen_final.json y resultados/pedidos_prueba.parquet.
"""
import json

import pandas as pd

import pedido as d
import prevision as p
import viabilidad as v
from calibrar_pedido import curvas, precio_referencia

RESULTADOS = v.RAIZ / "resultados"


def examen_prevision(ventas, lunes, horizonte):
    lunes = lunes[: len(lunes) - horizonte + 1]
    real = p.ventas_siguientes(ventas.unidades, horizonte).loc[lunes]
    media = p.media_previa(ventas.unidades, p.SEMANAS_MEDIA).loc[lunes] * horizonte
    modelo = p.prever(ventas, horizonte, lunes)
    p95 = p.prever(ventas, horizonte, lunes, cuantil=d.CUANTIL_ELEGIDO)
    return medir_prevision(real, media, modelo, p95)


def medir_prevision(real, media, modelo, p95):
    """Error del modelo y de la media, en total y por semana."""
    por_semana = lambda f: (real - f).abs().sum(axis=1) / real.sum(axis=1)  # noqa: E731
    return {
        "casos": int(real.size),
        "error_media_6": p.wape(real, media),
        "error_modelo": p.wape(real, modelo),
        "sesgo_media_6": media.sum().sum() / real.sum().sum() - 1,
        "sesgo_modelo": modelo.sum().sum() / real.sum().sum() - 1,
        "semanas_en_que_gana_el_modelo": int((por_semana(modelo) < por_semana(media)).sum()),
        "semanas": len(real),
        "casos_por_debajo_del_p95": float((real <= p95).mean().mean()),
        "error_por_semana": {
            f"{s:%Y-%m-%d}": [round(a, 4), round(b, 4)]
            for s, a, b in zip(real.index, por_semana(media), por_semana(modelo))
        },
    }


def tabla_pedidos(ventas, lunes, precio):
    regla = d.niveles_regla(ventas, lunes)[d.COLCHON_ELEGIDO]
    modelo = d.niveles_modelo(ventas, lunes, [d.CUANTIL_ELEGIDO])[d.CUANTIL_ELEGIDO]
    prevision = p.prever(ventas, d.PLAZO + 1, lunes)
    return detallar_pedidos(ventas, lunes, precio, regla, modelo, prevision)


def detallar_pedidos(ventas, lunes, precio, regla, modelo, prevision):
    demanda = ventas.unidades.loc[lunes]
    politicas = {"modelo": d.simular(demanda, modelo), "regla": d.simular(demanda, regla)}
    return detallar_simulacion(ventas, lunes, precio, politicas, prevision)


def detallar_simulacion(ventas, lunes, precio, politicas, prevision):
    """Una fila por lunes y producto con lo que hace cada política."""
    productos = ventas.unidades.columns
    demanda = pd.DataFrame(politicas["modelo"]["demanda"], lunes, productos)
    demanda = demanda.rename_axis(index="semana", columns="codigo_producto")
    columnas = {"ventas_reales": demanda, "prevision_2_semanas": prevision.round(1)}
    for nombre in ("modelo", "regla"):
        sim = politicas[nombre]
        for dato in ["objetivo", "disponible", "en_camino", "pedido", "perdidas"]:
            columnas[f"{dato}_{nombre}"] = pd.DataFrame(sim[dato], demanda.index, demanda.columns)
    tabla = pd.concat({c: t.stack() for c, t in columnas.items()}, axis=1).reset_index()
    tabla.columns = ["semana", "codigo_producto", *columnas]
    tabla.insert(2, "nombre", tabla.codigo_producto.map(ventas.nombres))
    tabla["precio"] = tabla.codigo_producto.map(precio).round(4)
    tabla["coste_unitario"] = (tabla.precio * d.COSTE).round(4)
    enteras = [c for c in tabla if c.split("_")[0] in {"objetivo", "disponible", "pedido", "perdidas"}]
    return tabla.astype(dict.fromkeys([*enteras, "ventas_reales"], int))


def main():
    ventas = p.cargar(hasta=v.FIN_PRUEBA)
    lunes = list(ventas.unidades.index[ventas.unidades.index >= v.INICIO_PRUEBA])
    precio = precio_referencia(p.cargar(hasta=v.INICIO_PRUEBA))
    curva = curvas(ventas, lunes, precio)
    elegidos = {"regla": d.COLCHON_ELEGIDO, "modelo": d.CUANTIL_ELEGIDO}
    resultado = {
        "prevision_1_semana": examen_prevision(ventas, lunes, 1),
        "prevision_2_semanas": examen_prevision(ventas, lunes, 2),
        "pedido_simulado": {f: curva[f][c] | {"parametro": c} for f, c in elegidos.items()},
        "stock_a_igualdad": {
            f"{medida}_{valor}": {f: d.stock_a_igualdad(curva[f], medida, valor) for f in curva}
            for medida in ("servicio", "unidades_servidas")
            for valor in (0.90, 0.925, 0.95)
        },
        "curvas": {f: {str(c): r for c, r in curva[f].items()} for f in curva},
    }
    RESULTADOS.mkdir(exist_ok=True)
    texto = json.dumps(resultado, ensure_ascii=False, indent=2)
    (RESULTADOS / "examen_final.json").write_text(texto + "\n", encoding="utf-8")
    tabla_pedidos(ventas, lunes, precio).to_parquet(RESULTADOS / "pedidos_prueba.parquet", index=False)
    print(json.dumps({c: r for c, r in resultado.items() if c != "curvas"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
