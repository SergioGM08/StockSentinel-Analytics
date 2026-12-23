"""Previsión de los productos nuevos: 13 a 52 semanas de historia y venta en el 75 % o más (D-34).

Los grupos se forman con lo que se sabía el lunes en que empieza cada periodo. Las previsiones de
los productos regulares no pasan por aquí y no cambian.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

import prevision as p
import viabilidad as v

MINIMO_HISTORIA = 13
MINIMO_MEDIA = 6  # las medias de 13 y 26 semanas usan las que haya a partir de este número
SEMANAS_PERIODO = 12
# Elegidos con src/validar_nuevos.py antes de mirar estos productos en la prueba (D-36).
COLCHON_ELEGIDO = 1.6
CUANTIL_ELEGIDO = 0.95
# Dos ensayos con la forma de la prueba, uno detrás de otro y terminados antes de que empiece.
ENSAYOS = [v.INICIO_PRUEBA - pd.Timedelta(weeks=n * SEMANAS_PERIODO) for n in (2, 1)]
APRENDER_DE = {
    "LightGBM de los regulares": ["regulares"],
    "LightGBM de regulares y nuevos": ["regulares", "nuevos"],
    "LightGBM solo de nuevos": ["nuevos"],
}


def clasificar(unidades, inicio):
    """Códigos regulares y nuevos el lunes `inicio`, solo con ventas anteriores."""
    antes = unidades.loc[: inicio - pd.Timedelta(days=1)]
    con_venta = antes > 0
    antes = antes.loc[:, con_venta.any()]
    con_venta = con_venta[antes.columns]
    historia = (inicio - con_venta.idxmax()) // pd.Timedelta(weeks=1)
    vende = con_venta.sum() >= v.UMBRAL_REGULAR * historia
    regular = historia >= v.SEMANAS_HISTORIA
    nuevo = (historia >= MINIMO_HISTORIA) & ~regular
    return {
        "regulares": list(antes.columns[vende & regular]),
        "nuevos": list(antes.columns[vende & nuevo]),
    }


def elegir(ventas, codigos):
    """Las mismas ventas, solo con los productos indicados."""
    navidad = pd.Series(ventas.navidad, ventas.unidades.columns)[codigos].to_numpy()
    return p.Ventas(
        ventas.unidades[codigos], ventas.facturas[codigos], ventas.precio[codigos], navidad,
        ventas.nombres,
    )


@dataclass
class Periodo:
    """Ventas de cada grupo y los 12 lunes que se van a prever."""

    regulares: p.Ventas
    nuevos: p.Ventas
    lunes: list
    precio: pd.Series


def preparar(ventas, inicio):
    """Forma los grupos el lunes `inicio` y quita todo lo posterior a las 12 semanas."""
    fin = inicio + pd.Timedelta(weeks=SEMANAS_PERIODO - 1)
    hasta_fin = p.Ventas(
        ventas.unidades.loc[:fin], ventas.facturas.loc[:fin], ventas.precio.loc[:fin],
        ventas.navidad, ventas.nombres,
    )
    grupos = clasificar(hasta_fin.unidades, inicio)
    lunes = list(hasta_fin.unidades.loc[inicio:].index)
    nuevos = elegir(hasta_fin, grupos["nuevos"])
    precio = nuevos.precio.loc[: inicio - pd.Timedelta(days=1)].iloc[-13:].mean()
    return Periodo(elegir(hasta_fin, grupos["regulares"]), nuevos, lunes, precio)


def prever(periodo, horizonte, cuantil=0.5, aprender_de=("regulares", "nuevos")):
    """Ventas de los productos nuevos en `horizonte` semanas, desde cada lunes del periodo."""
    tienda = periodo.regulares.unidades
    tablas = []
    for grupo in ("regulares", "nuevos"):
        ventas = getattr(periodo, grupo)
        x, escala = p.variables(ventas, horizonte, MINIMO_MEDIA, tienda)
        real, posible = p.casos_reales(ventas, horizonte, x, escala)
        tablas.append((x, escala, real, posible & (grupo in aprender_de)))
    x, escala, real, posible = (pd.concat(t) for t in zip(*tablas))
    es_nuevo = np.repeat([False, True], [len(t[0]) for t in tablas])
    prevision = p.entrenar_y_prever(
        x, escala, real, posible, horizonte, periodo.lunes, cuantil, objetivo=es_nuevo
    )
    return prevision[periodo.nuevos.unidades.columns]
