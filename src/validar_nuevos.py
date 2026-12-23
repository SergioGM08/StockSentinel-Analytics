"""Elige cómo prever y pedir los productos nuevos sin mirar la prueba (D-35 y D-36).

Hace dos ensayos de 12 semanas anteriores a la prueba, del 28-3 al 19-6-2011 y del 20-6 al
11-9-2011. En cada uno forma el grupo de nuevos con lo que se sabía al empezar, igual que en la
prueba. Requiere haber ejecutado antes `dbt build`.
"""
import pandas as pd

import pedido as d
import prevision as p
import productos_nuevos as n
import viabilidad as v


def juntar(tablas):
    """Une los ensayos como si fueran productos distintos de las mismas 12 semanas."""
    return pd.concat([t.reset_index(drop=True) for t in tablas], axis=1, ignore_index=True)


def comparar(periodos, horizonte):
    previsiones = {"Media de 6 semanas": [], **{m: [] for m in n.APRENDER_DE}}
    reales = []
    for periodo in periodos:
        u, lunes = periodo.nuevos.unidades, periodo.lunes[: len(periodo.lunes) - horizonte + 1]
        reales.append(p.ventas_siguientes(u, horizonte).loc[lunes])
        previsiones["Media de 6 semanas"].append(
            p.media_previa(u, p.SEMANAS_MEDIA).loc[lunes] * horizonte
        )
        for metodo, grupos in n.APRENDER_DE.items():
            previsiones[metodo].append(n.prever(periodo, horizonte, aprender_de=grupos).loc[lunes])
    real = juntar(reales)
    print(f"\nPlazo de {horizonte} semana(s): {real.size:,} casos")
    for metodo, partes in previsiones.items():
        junta = juntar(partes)
        cada_uno = "  ".join(f"{100 * p.wape(r, f):.1f} %" for r, f in zip(reales, partes))
        sesgo = junta.sum().sum() / real.sum().sum() - 1
        print(
            f"{metodo:<32} error {100 * p.wape(real, junta):.1f} %  "
            f"sesgo {100 * sesgo:+.1f} %  por ensayo {cada_uno}"
        )


def curvas(periodos, cuantiles=d.CUANTILES):
    """Resultado de cada colchón y de cada cuantil, con todos los periodos juntos."""
    demanda = juntar([q.nuevos.unidades.loc[q.lunes] for q in periodos])
    precio = juntar([q.precio.to_frame().T for q in periodos]).iloc[0]
    regla = [d.niveles_regla(q.nuevos, q.lunes) for q in periodos]
    niveles = {
        "regla": {c: juntar([r[c] for r in regla]) for c in d.COLCHONES},
        "modelo": {
            c: juntar([n.prever(q, d.PLAZO + 1, c) for q in periodos]) for c in cuantiles
        },
    }
    return {
        familia: {c: d.resumir(d.simular(demanda, s), precio) for c, s in tabla.items()}
        for familia, tabla in niveles.items()
    }


def main():
    ventas = p.cargar(hasta=v.INICIO_PRUEBA, solo_regulares=False)
    periodos = [n.preparar(ventas, inicio) for inicio in n.ENSAYOS]
    for q in periodos:
        print(f"Desde el {q.lunes[0]:%d-%m-%Y}: {q.nuevos.unidades.shape[1]} nuevos y "
              f"{q.regulares.unidades.shape[1]} regulares")
    for horizonte in (1, 2):
        comparar(periodos, horizonte)
    for familia, curva in curvas(periodos).items():
        elegido = d.calibrar(curva)
        print(f"\n{familia}: parámetro elegido {elegido}")
        for c in curva if familia == "modelo" else [1.0, 1.5, d.COLCHON_ELEGIDO, 2.0, elegido]:
            r = curva[c]
            print(
                f"  {c:<6} servicio {100 * r['servicio']:.1f} %  servidas "
                f"{100 * r['unidades_servidas']:.1f} %  stock {r['stock_medio']:,.0f} £  "
                f"coste {r['coste_total']:,.0f} £"
            )


if __name__ == "__main__":
    main()
