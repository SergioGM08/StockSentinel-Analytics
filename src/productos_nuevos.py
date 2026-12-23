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


def edad(ventas):
    """Semanas abiertas desde la primera venta, hasta 52, conocidas cada lunes."""
    return ventas.unidades.notna().cumsum().shift(1).clip(upper=52)


def prever_grupos(grupos, tienda, horizonte, lunes, cuantil=0.5, con_edad=False):
    """Junta varios grupos en un modelo y prevé los que se pidan.

    Cada grupo es (ventas, aprende, objetivo). `aprende` dice si el modelo entrena con él: sí, no o
    una matriz [semana, producto]. La dinámica de la tienda se mide con las unidades de `tienda`.
    """
    tablas = []
    for ventas, aprende, _ in grupos:
        x, escala = p.variables(ventas, horizonte, MINIMO_MEDIA, tienda)
        if con_edad:
            x["edad"] = edad(ventas).to_numpy(float).ravel()
        real, posible = p.casos_reales(ventas, horizonte, x, escala)
        tablas.append((x, escala, real, posible & np.asarray(aprende).ravel()))
    x, escala, real, posible = (pd.concat(t) for t in zip(*tablas))
    es_objetivo = np.repeat([objetivo for *_, objetivo in grupos], [len(t[0]) for t in tablas])
    return p.entrenar_y_prever(
        x, escala, real, posible, horizonte, lunes, cuantil, objetivo=es_objetivo
    )


def prever(periodo, horizonte, cuantil=0.5, aprender_de=("regulares", "nuevos")):
    """Ventas de los productos nuevos en `horizonte` semanas, desde cada lunes del periodo."""
    grupos = [
        (periodo.regulares, "regulares" in aprender_de, False),
        (periodo.nuevos, "nuevos" in aprender_de, True),
    ]
    prevision = prever_grupos(
        grupos, periodo.regulares.unidades, horizonte, periodo.lunes, cuantil
    )
    return prevision[periodo.nuevos.unidades.columns]
