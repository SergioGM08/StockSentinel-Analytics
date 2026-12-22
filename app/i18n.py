"""Textos de la web en español e inglés. Los datos, como los nombres de producto, no se traducen."""
import pandas as pd

from consultas import SIGNIFICADO, SIMULADO, VARIACION

IDIOMAS = {"es": "ES", "en": "EN"}
MESES = {
    "es": (
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre"
    ).split(),
    "en": (
        "January February March April May June July August September October November December"
    ).split(),
}

TEXTOS = {
    "es": {
        "modo": "Modo oscuro o claro",
        "modo_dark": "🌙 Oscuro",
        "modo_light": "☀️ Claro",
        "titulo": "Pedido de la semana",
        "subtitulo": "Qué pedir, cuánto y por qué, en una tienda online de regalos.",
        "semana": "Semana",
        "lunes": "Lunes {fecha}",
        "coste_pedido": "Coste del pedido",
        "unidades": "Unidades",
        "productos_pedir": "Productos que pedir",
        "productos_urgentes": "Productos urgentes",
        "agotar": "Qué se puede agotar",
        "llega": "El pedido llega el lunes {fecha}. Estos productos pueden faltar antes.",
        "que_mostrar": "Productos que se muestran",
        "ver_urgente": "Solo urgentes",
        "ver_en riesgo": "También en riesgo",
        "sin_avisos": "Esta semana no hay ninguno.",
        "pedir": "Qué hay que pedir",
        "pulsa": "Pulsa un producto, aquí o en la tabla de arriba, para ver por qué se pide esa cantidad.",
        "buscar": "Buscar un producto",
        "buscar_ejemplo": "Escribe su nombre en inglés, por ejemplo: lunch bag",
        "descargar": "Descargar el pedido",
        "archivo": "pedido",
        "producto": "Producto",
        "codigo": "Código",
        "aviso": "Aviso",
        "hay": "Hay",
        "hay_ayuda": "Unidades en el almacén ese lunes.",
        "espera": "Se espera vender",
        "espera_ayuda": "Unidades, antes de que llegue el pedido.",
        "alta": "Si se vende más",
        "alta_ayuda": "Unas ventas altas: solo 1 de cada 5 veces se vendería más que esto.",
        "se_pide": "Se pide",
        "se_pide_ayuda": "Unidades del pedido de esta semana.",
        "coste": "Coste (£)",
        "coste_ayuda": "A precio de compra, que es un supuesto.",
        "por_que": "Por qué se pide esta cantidad",
        "cubrir": "Lo que haya tiene que durar dos semanas: hasta que llegue el pedido de hoy y, después, el de la semana que viene.",
        "no_se_pide": "Ya hay suficiente, así que esta semana no se pide.",
        "c_prevision": "Se espera vender en 2 semanas",
        "c_colchon": "Colchón, por si se vende más",
        "c_nivel": "Hace falta",
        "c_stock": "Hay en el almacén",
        "c_pedido": "Se pide",
        "f_coste": "**Coste:** {coste}, a {unitario} la unidad.",
        "f_media": "**Ventas recientes:** {media} unidades por semana, de media en las últimas 6.",
        "f_fiabilidad": "**Fiabilidad de la previsión:** {fiabilidad}, comparada con los demás productos.",
        "f_aviso": "**Aviso:** {aviso}.",
        "pie": (
            "Proyecto de porfolio de Sergio. [Código y metodología]({repo}). Datos: Chen, D. (2012), "
            "[Online Retail II]({datos}), UCI Machine Learning Repository, con licencia "
            "[CC BY 4.0]({licencia}), limpiados y adaptados."
        ),
    },
    "en": {
        "modo": "Dark or light mode",
        "modo_dark": "🌙 Dark",
        "modo_light": "☀️ Light",
        "titulo": "This week's order",
        "subtitulo": "What to order, how much and why, for an online gift shop.",
        "semana": "Week",
        "lunes": "Monday {fecha}",
        "coste_pedido": "Order cost",
        "unidades": "Units",
        "productos_pedir": "Products to order",
        "productos_urgentes": "Urgent products",
        "agotar": "What may run out",
        "llega": "The order arrives on Monday {fecha}. These products may run out before then.",
        "que_mostrar": "Products shown",
        "ver_urgente": "Urgent only",
        "ver_en riesgo": "Also at risk",
        "sin_avisos": "There are none this week.",
        "pedir": "What to order",
        "pulsa": "Click a product, here or in the table above, to see why that amount is ordered.",
        "buscar": "Find a product",
        "buscar_ejemplo": "Type its name, for example: lunch bag",
        "descargar": "Download the order",
        "archivo": "order",
        "producto": "Product",
        "codigo": "Code",
        "aviso": "Warning",
        "hay": "In stock",
        "hay_ayuda": "Units in the warehouse that Monday.",
        "espera": "Expected sales",
        "espera_ayuda": "Units, before the order arrives.",
        "alta": "If sales are high",
        "alta_ayuda": "High sales: only 1 time in 5 would sales be above this.",
        "se_pide": "To order",
        "se_pide_ayuda": "Units in this week's order.",
        "coste": "Cost (£)",
        "coste_ayuda": "At purchase cost, which is an assumption.",
        "por_que": "Why this amount is ordered",
        "cubrir": "Stock has to last two weeks: until today's order arrives and then until next week's does.",
        "no_se_pide": "There is already enough, so nothing is ordered this week.",
        "c_prevision": "Expected sales in 2 weeks",
        "c_colchon": "Safety margin, in case more is sold",
        "c_nivel": "Needed",
        "c_stock": "In the warehouse",
        "c_pedido": "To order",
        "f_coste": "**Cost:** {coste}, at {unitario} per unit.",
        "f_media": "**Recent sales:** {media} units per week, on average over the last 6.",
        "f_fiabilidad": "**Forecast reliability:** {fiabilidad}, compared with the other products.",
        "f_aviso": "**Warning:** {aviso}.",
        "pie": (
            "Portfolio project by Sergio. [Code and methodology (in Spanish)]({repo}). Data: Chen, D. "
            "(2012), [Online Retail II]({datos}), UCI Machine Learning Repository, licensed under "
            "[CC BY 4.0]({licencia}), cleaned and adapted."
        ),
    },
}

ETIQUETAS = {
    "es": {"urgente": "🔴 Urgente", "en riesgo": "🟠 En riesgo", "ninguno": "ninguno"},
    "en": {
        "urgente": "🔴 Urgent",
        "en riesgo": "🟠 At risk",
        "ninguno": "none",
        "alta": "high",
        "media": "medium",
        "baja": "low",
    },
}

# Las frases que escriben las consultas, en inglés.
FRASES_EN = {
    SIMULADO: (
        "Simulation: the sales are real, from 2011. The stock, the lead time (1 week) and the "
        "purchase cost (50% of the price) are assumptions."
    ),
    VARIACION: (
        "The order for a single product changes if the model is trained again: in one example we "
        "checked, between 70 and 128 units. The totals are stable."
    ),
    SIGNIFICADO["urgente"]: "They will most likely run out before the order arrives.",
    SIGNIFICADO["en riesgo"]: "They could run out if sales are higher than usual.",
}


def texto(idioma, clave, **valores):
    return TEXTOS[idioma][clave].format(**valores)


def etiqueta(idioma, valor):
    return ETIQUETAS[idioma].get(valor, valor)


def frase(idioma, original):
    """Una frase de las consultas en el idioma elegido."""
    return original if idioma == "es" else FRASES_EN[original]


def fecha(idioma, dia, con_ano=True):
    dia = pd.Timestamp(dia)
    de = " de " if idioma == "es" else " "
    partes = [str(dia.day), MESES[idioma][dia.month - 1]] + ([str(dia.year)] if con_ano else [])
    return de.join(partes)


def numero(idioma, valor, decimales=0):
    """72.441 y 1,63 en español; 72,441 y 1.63 en inglés."""
    n = f"{valor:,.{decimales}f}"
    return n.translate(str.maketrans(",.", ".,")) if idioma == "es" else n


def libras(idioma, valor, decimales=0):
    n = numero(idioma, valor, decimales)
    return f"{n} £" if idioma == "es" else f"£{n}"
