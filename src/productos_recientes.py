"""Previsión de los productos con menos de 13 semanas de historia y de los lanzamientos (D-37).

A diferencia de los demás grupos, estos entran durante el periodo: cada uno, el primer lunes en que
reúne 6 semanas de historia y ha vendido en el 75 % o más de ellas. Antes no tienen previsión.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

import pedido as d
import prevision as p
import productos_nuevos as n
import viabilidad as v

SEMANAS_ENTRADA = 6
METODOS = {
    "LightGBM de los regulares": {"aprender_de": ["regulares"]},
    "LightGBM de regulares y nuevos": {"aprender_de": ["regulares", "nuevos"]},
    "LightGBM de todos": {"aprender_de": ["regulares", "nuevos", "recientes"]},
    "LightGBM de todos, con la edad": {
        "aprender_de": ["regulares", "nuevos", "recientes"], "con_edad": True
    },
}
# Elegidos con src/validar_recientes.py antes de mirar estos productos en la prueba (D-38 y D-39).
METODO_ELEGIDO = "LightGBM de todos, con la edad"
COLCHON_ELEGIDO = 1.3
CUANTIL_ELEGIDO = 0.95


def cumple_entrada(unidades):
    """Matriz [semana, producto]: si ese lunes cumple la condición, con lo vendido antes."""
    con_venta = unidades > 0
    primera = con_venta.idxmax().where(con_venta.any())
    semanas = np.array([(s - primera) / pd.Timedelta(weeks=1) for s in unidades.index])
    vendidas = con_venta.cumsum().shift(1, fill_value=0).to_numpy()
    cumple = (semanas >= SEMANAS_ENTRADA) & (vendidas >= v.UMBRAL_REGULAR * semanas)
    return pd.DataFrame(cumple, unidades.index, unidades.columns)


@dataclass
class Periodo:
    """Los tres grupos, los 12 lunes y desde cuándo se prevé cada producto reciente."""

    base: n.Periodo
    candidatos: p.Ventas  # menos de 13 semanas de historia al empezar, o lanzados después
    aprende: pd.DataFrame  # [semana, producto]: desde el primer lunes en que cumplió la condición
    entrada: pd.Series  # primer lunes del periodo en que la cumple, solo de los que entran
    dentro: pd.DataFrame  # [lunes, producto que entra]: si ya ha entrado
    precio: pd.Series

    @property
    def lunes(self):
        return self.base.lunes

    @property
    def recientes(self):
        """Ventas de los productos que llegan a entrar."""
        return n.elegir(self.candidatos, list(self.entrada.index))


def preparar(ventas, inicio):
    """Forma los grupos el lunes `inicio` y busca cuándo entra cada producto reciente."""
    base = n.preparar(ventas, inicio)
    fin = base.lunes[-1]
    u = ventas.unidades.loc[:fin]
    primera = (u > 0).idxmax().where((u > 0).any())
    hasta_fin = p.Ventas(
        u, ventas.facturas.loc[:fin], ventas.precio.loc[:fin], ventas.navidad, ventas.nombres
    )
    limite = inicio - pd.Timedelta(weeks=n.MINIMO_HISTORIA)
    candidatos = n.elegir(hasta_fin, list(u.columns[primera > limite]))
    cumple = cumple_entrada(candidatos.unidades)
    en_periodo = cumple.loc[inicio:]
    entrada = en_periodo.idxmax()[en_periodo.any()]
    dentro = en_periodo[entrada.index].cummax()
    precio = pd.Series(
        {
            c: candidatos.precio.loc[: lunes - pd.Timedelta(days=1), c].iloc[-13:].mean()
            for c, lunes in entrada.items()
        }
    )
    return Periodo(base, candidatos, cumple.cummax(), entrada, dentro, precio)


def prever(periodo, horizonte, cuantil=0.5, aprender_de=("regulares", "nuevos"), con_edad=False):
    """Previsión de los que entran, desde cada lunes. Vacía antes de que entren."""
    base = periodo.base
    grupos = [
        (base.regulares, "regulares" in aprender_de, False),
        (base.nuevos, "nuevos" in aprender_de, False),
        (periodo.candidatos, periodo.aprende & ("recientes" in aprender_de), True),
    ]
    prevision = n.prever_grupos(
        grupos, base.regulares.unidades, horizonte, periodo.lunes, cuantil, con_edad
    )
    return prevision[periodo.entrada.index].where(periodo.dentro)


def simular(demanda, niveles, dentro, plazo=d.PLAZO):
    """Simula cada producto desde el lunes en que entra. Antes, todo es 0.

    Como en los demás grupos, cada producto empieza con el stock de su primer nivel objetivo.
    """
    demanda, niveles, dentro = (np.asarray(m) for m in (demanda, niveles, dentro))
    primero = dentro.argmax(axis=0)
    salida = {}
    for t in np.unique(primero):
        columnas = primero == t
        parte = d.simular(demanda[t:, columnas], niveles[t:, columnas], plazo)
        for medida, matriz in parte.items():
            salida.setdefault(medida, np.zeros(demanda.shape))[t:, columnas] = matriz
    return salida
