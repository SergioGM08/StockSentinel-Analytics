"""Elige cómo prever y pedir los productos recientes sin mirar la prueba (D-38 y D-39).

Usa los mismos dos ensayos de 12 semanas que src/validar_nuevos.py. Requiere haber ejecutado antes
`dbt build`.
"""
import pedido as d
import prevision as p
import productos_nuevos as n
import productos_recientes as r
import viabilidad as v
from validar_nuevos import juntar


def casos(periodo, horizonte):
    """Venta real y media de 6 semanas, solo en los lunes en que el producto ya ha entrado."""
    u, lunes = periodo.recientes.unidades, periodo.lunes[: len(periodo.lunes) - horizonte + 1]
    dentro = periodo.dentro.loc[lunes]
    real = p.ventas_siguientes(u, horizonte).loc[lunes].where(dentro)
    media = p.media_previa(u, p.SEMANAS_MEDIA).loc[lunes].where(dentro) * horizonte
    return real, media


def error(real, prevision):
    """WAPE de los casos con producto dentro. Si alguno no tiene previsión, falla."""
    con_caso = real.stack().dropna().to_frame()
    return p.wape(con_caso, prevision.stack().reindex(con_caso.index).to_frame())


def comparar(periodos, horizonte):
    reales, medias = zip(*(casos(q, horizonte) for q in periodos))
    previsiones = {"Media de 6 semanas": medias}
    for metodo, opciones in r.METODOS.items():
        previsiones[metodo] = [
            r.prever(q, horizonte, **opciones).loc[real.index] for q, real in zip(periodos, reales)
        ]
    real = juntar(reales)
    print(f"\nPlazo de {horizonte} semana(s): {int(real.count().sum()):,} casos")
    for metodo, partes in previsiones.items():
        junta = juntar(partes)
        cada_uno = "  ".join(f"{100 * error(a, f):.1f} %" for a, f in zip(reales, partes))
        sesgo = junta.sum().sum() / real.sum().sum() - 1
        print(
            f"{metodo:<32} error {100 * error(real, junta):.1f} %  "
            f"sesgo {100 * sesgo:+.1f} %  por ensayo {cada_uno}", flush=True
        )


def curvas(periodos, opciones, cuantiles=d.CUANTILES):
    demanda = juntar([q.recientes.unidades.loc[q.lunes] for q in periodos])
    dentro = juntar([q.dentro for q in periodos])
    precio = juntar([q.precio.to_frame().T for q in periodos]).iloc[0]
    regla = [d.niveles_regla(q.recientes, q.lunes) for q in periodos]
    niveles = {
        "regla": {c: juntar([x[c] for x in regla]) for c in d.COLCHONES},
        "modelo": {
            c: juntar([r.prever(q, d.PLAZO + 1, c, **opciones) for q in periodos])
            for c in cuantiles
        },
    }
    return {
        familia: {c: d.resumir(r.simular(demanda, s, dentro), precio) for c, s in tabla.items()}
        for familia, tabla in niveles.items()
    }


def main():
    ventas = p.cargar(hasta=v.INICIO_PRUEBA, solo_regulares=False)
    periodos = [r.preparar(ventas, inicio) for inicio in n.ENSAYOS]
    for q in periodos:
        print(f"Desde el {q.lunes[0]:%d-%m-%Y}: entran {len(q.entrada)} de {q.candidatos.unidades.shape[1]}, "
              f"{int((q.entrada == q.lunes[0]).sum())} el primer lunes")
    for horizonte in (1, 2):
        comparar(periodos, horizonte)
    for familia, curva in curvas(periodos, r.METODOS[r.METODO_ELEGIDO]).items():
        elegido = d.calibrar(curva)
        print(f"\n{familia}: parámetro elegido {elegido}")
        for c in curva if familia == "modelo" else [1.0, n.COLCHON_ELEGIDO, 2.0, elegido]:
            x = curva[c]
            print(
                f"  {c:<6} servicio {100 * x['servicio']:.1f} %  servidas "
                f"{100 * x['unidades_servidas']:.1f} %  stock {x['stock_medio']:,.0f} £  "
                f"coste {x['coste_total']:,.0f} £"
            )


if __name__ == "__main__":
    main()
