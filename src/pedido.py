"""Convierte la previsión en un pedido semanal y simula el stock (D-19 a D-22).

El stock, el plazo y los costes son SUPUESTOS: los datos solo traen ventas. Cada lunes:
  1. llega lo pedido el lunes anterior;
  2. se pide lo que falta para llegar al nivel objetivo S, contando lo que ya hay;
  3. se vende durante la semana. Lo que no se puede servir se pierde.
"""
import numpy as np

import prevision as p

PLAZO = 1  # semanas que tarda en llegar un pedido
SEMANAS_CUBIERTAS = PLAZO + 1  # hasta que llegue el pedido siguiente
COSTE = 0.50  # coste de compra, en proporción al precio de venta
MANTENER_ANIO = 0.25  # tener 1 £ de stock durante un año cuesta 0,25 £
SERVICIO = 0.95  # semanas con ventas en las que no debe faltar nada
CUANTILES = [0.80, 0.85, 0.90, 0.925, 0.95, 0.96, 0.97, 0.98, 0.99]
COLCHONES = [round(0.1 * i, 1) for i in range(61)]

# Elegidos con src/calibrar_pedido.py antes de abrir la prueba (D-22). No se tocan después.
COLCHON_ELEGIDO = 1.8
CUANTIL_ELEGIDO = 0.95


def niveles_regla(ventas, lunes):
    """Regla simple: media de 6 semanas para el plazo, más un colchón igual para todos."""
    media = p.media_previa(ventas.unidades, p.SEMANAS_MEDIA).loc[lunes] * SEMANAS_CUBIERTAS
    return {c: media * (1 + c) for c in COLCHONES}


def niveles_modelo(ventas, lunes, cuantiles=CUANTILES):
    """El modelo prevé directamente las ventas que solo se superan en (1 - cuantil) de los casos."""
    return {q: p.prever(ventas, SEMANAS_CUBIERTAS, lunes, cuantil=q) for q in cuantiles}


def simular(demanda, niveles):
    """Simula todas las semanas. Se empieza con el stock del primer nivel objetivo.

    demanda y niveles: matrices [semana, producto]. Devuelve un diccionario de matrices iguales.
    """
    demanda = np.asarray(demanda, float)
    objetivo = np.ceil(np.asarray(niveles, float) - 1e-9)
    n, k = demanda.shape
    en_camino = np.zeros((n + PLAZO, k))
    stock = objetivo[0].copy()
    salida = {c: np.zeros((n, k)) for c in ["disponible", "en_camino", "pedido", "perdidas", "medio"]}
    for t in range(n):
        stock = stock + en_camino[t]
        pendiente = en_camino[t + 1 :].sum(axis=0)
        pedido = np.maximum(0, objetivo[t] - stock - pendiente)
        en_camino[t + PLAZO] += pedido
        servido = np.minimum(stock, demanda[t])
        # Con ventas repartidas por igual en la semana, el stock baja en línea recta hasta agotarse.
        duracion = np.divide(servido, demanda[t], out=np.ones(k), where=demanda[t] > 0)
        salida["medio"][t] = (stock - servido / 2) * duracion
        salida["disponible"][t] = stock
        salida["en_camino"][t] = pendiente
        salida["pedido"][t] = pedido
        salida["perdidas"][t] = demanda[t] - servido
        stock = stock - servido
    return salida | {"demanda": demanda, "objetivo": objetivo}


def resumir(sim, precio):
    """Indicadores de una simulación. Los importes de stock van a precio de coste."""
    con_ventas = sim["demanda"] > 0
    coste = np.asarray(precio) * COSTE
    stock = (sim["medio"] * coste).sum(axis=1).mean()
    mantener = stock * MANTENER_ANIO / 52 * len(sim["demanda"])
    margen_perdido = (sim["perdidas"] * (np.asarray(precio) - coste)).sum()
    return {
        "servicio": float((sim["perdidas"][con_ventas] == 0).mean()),
        "unidades_servidas": float(1 - sim["perdidas"].sum() / sim["demanda"].sum()),
        "stock_medio": float(stock),
        "coste_mantener": float(mantener),
        "margen_perdido": float(margen_perdido),
        "coste_total": float(mantener + margen_perdido),
    }


def calibrar(curva, servicio=SERVICIO):
    """Menor parámetro que llega al servicio pedido. Si ninguno llega, el mayor."""
    for parametro in sorted(curva):
        if curva[parametro]["servicio"] >= servicio:
            return parametro
    return max(curva)


def stock_a_igualdad(curva, medida, valor):
    """Stock medio con el que `medida` llega justo a `valor`, interpolando entre lo probado."""
    parametros = sorted(curva)
    x = np.maximum.accumulate([curva[c][medida] for c in parametros])
    if not x[0] <= valor <= x[-1]:
        return float("nan")
    return float(np.interp(valor, x, [curva[c]["stock_medio"] for c in parametros]))
