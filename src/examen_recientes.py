"""Resultado de los productos recientes en las 12 semanas de prueba, aparte de los demás grupos.

El método y los parámetros se fijaron antes con src/validar_recientes.py. Escribe en resultados/:
  - examen_recientes.json: error, pedido simulado y cobertura;
  - pedidos_recientes.parquet y previsiones_recientes.parquet, con las mismas columnas que las de los
    regulares y una fila por producto solo desde el lunes en que entra.
Requiere haber ejecutado antes `dbt build`.
"""
import json

import pandas as pd

import pedido as d
import prevision as p
import productos_nuevos as n
import productos_recientes as r
import viabilidad as v
from examen_final import RESULTADOS, detallar_simulacion
from preparar_consultas import CUANTILES, nombre, ordenar_cuantiles
from validar_recientes import casos, error

OPCIONES = r.METODOS[r.METODO_ELEGIDO]


def cobertura(ventas, periodo):
    """Parte del importe de la prueba. `recientes` solo cuenta desde que cada producto entra."""
    importe = (ventas.unidades * ventas.precio).loc[periodo.lunes].fillna(0)
    total = importe.sum().sum()
    propios = importe[periodo.entrada.index]
    return {
        "regulares": float(importe[periodo.base.regulares.unidades.columns].sum().sum() / total),
        "nuevos": float(importe[periodo.base.nuevos.unidades.columns].sum().sum() / total),
        "recientes": float(propios.where(periodo.dentro, 0).sum().sum() / total),
        "recientes_antes_de_entrar": float(propios.where(~periodo.dentro, 0).sum().sum() / total),
    }


def examen_prevision(periodo, horizonte, prevision):
    real, media = casos(periodo, horizonte)
    modelo = prevision[horizonte, 0.5].loc[real.index]
    p95 = prevision[horizonte, r.CUANTIL_ELEGIDO].loc[real.index]
    con_caso = real.notna()
    por_semana = lambda f: (real - f).abs().sum(axis=1) / real.sum(axis=1)  # noqa: E731
    return {
        "casos": int(con_caso.sum().sum()),
        "error_media_6": error(real, media),
        "error_modelo": error(real, modelo),
        "sesgo_media_6": media.sum().sum() / real.sum().sum() - 1,
        "sesgo_modelo": modelo.sum().sum() / real.sum().sum() - 1,
        "semanas_en_que_gana_el_modelo": int((por_semana(modelo) < por_semana(media)).sum()),
        "semanas": len(real),
        "casos_por_debajo_del_cuantil": float((real <= p95).sum().sum() / con_caso.sum().sum()),
    }


def solo_dentro(tabla, periodo):
    """Quita las filas anteriores a la entrada de cada producto."""
    return tabla[tabla.semana >= tabla.codigo_producto.map(periodo.entrada)].reset_index(drop=True)


def tabla_previsiones(periodo, prevision):
    media = p.media_previa(periodo.recientes.unidades, p.SEMANAS_MEDIA).loc[periodo.lunes]
    columnas = {"media_6": media}
    columnas |= {nombre(h, q): prevision[h, q] for h, qs in CUANTILES.items() for q in qs}
    tabla = pd.concat({c: t.stack() for c, t in columnas.items()}, axis=1).reset_index()
    tabla.columns = ["semana", "codigo_producto", *columnas]
    return ordenar_cuantiles(solo_dentro(tabla, periodo)).round(dict.fromkeys(columnas, 2))


def main():
    ventas = p.cargar(hasta=v.FIN_PRUEBA, solo_regulares=False)
    periodo = r.preparar(ventas, v.INICIO_PRUEBA)
    recientes, lunes, precio = periodo.recientes, periodo.lunes, periodo.precio
    plazo = d.PLAZO + 1
    pares = {(h, q) for h, qs in CUANTILES.items() for q in qs} | {(plazo, q) for q in d.CUANTILES}
    pares |= {(h, r.CUANTIL_ELEGIDO) for h in (1, plazo)}
    prevision = {(h, q): r.prever(periodo, h, q, **OPCIONES) for h, q in sorted(pares)}

    niveles = {
        "regla": d.niveles_regla(recientes, lunes),
        "modelo": {q: prevision[plazo, q] for q in d.CUANTILES},
    }
    demanda = recientes.unidades.loc[lunes]
    simulado = {
        f: {c: r.simular(demanda, s, periodo.dentro) for c, s in tabla.items()}
        for f, tabla in niveles.items()
    }
    curva = {f: {c: d.resumir(s, precio) for c, s in x.items()} for f, x in simulado.items()}
    elegidos = {"regla": r.COLCHON_ELEGIDO, "modelo": r.CUANTIL_ELEGIDO}
    resultado = {
        "candidatos": periodo.candidatos.unidades.shape[1],
        "productos": len(periodo.entrada),
        "entran_por_semana": {f"{s:%Y-%m-%d}": int((periodo.entrada == s).sum()) for s in lunes},
        "cobertura": cobertura(ventas, periodo),
        "prevision_1_semana": examen_prevision(periodo, 1, prevision),
        "prevision_2_semanas": examen_prevision(periodo, 2, prevision),
        "pedido_simulado": {f: curva[f][c] | {"parametro": c} for f, c in elegidos.items()},
        "stock_a_igualdad": {
            f"{medida}_{valor}": {f: d.stock_a_igualdad(curva[f], medida, valor) for f in curva}
            for medida in ("servicio", "unidades_servidas")
            for valor in (0.90, 0.925, 0.95)
        },
        "curvas": {f: {str(c): x for c, x in curva[f].items()} for f in curva},
    }
    texto = json.dumps(resultado, ensure_ascii=False, indent=2)
    (RESULTADOS / "examen_recientes.json").write_text(texto + "\n", encoding="utf-8")
    pedidos = detallar_simulacion(
        recientes, lunes, precio, {f: simulado[f][c] for f, c in elegidos.items()},
        prevision[plazo, 0.5],
    )
    solo_dentro(pedidos, periodo).to_parquet(RESULTADOS / "pedidos_recientes.parquet", index=False)
    tabla_previsiones(periodo, prevision).to_parquet(
        RESULTADOS / "previsiones_recientes.parquet", index=False
    )
    print(json.dumps({c: x for c, x in resultado.items() if c != "curvas"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
