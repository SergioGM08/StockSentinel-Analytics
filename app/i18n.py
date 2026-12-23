"""Textos de la web en español e inglés. Los datos, como los nombres de producto, no se traducen."""
import re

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
        "t_pedido": "Pedido",
        "t_sobra": "Lo que sobra",
        "t_acierta": "¿Acierta?",
        "que_semana_anterior": "frente a la anterior",
        "diferencia": "Debajo de cada cifra, la diferencia con la semana anterior.",
        "entran_salen": "Hay {entran} productos que la semana anterior no se pidieron, y {salen} que dejan de pedirse.",
        "coste_pedido": "Coste del pedido",
        "unidades": "Unidades",
        "productos_pedir": "Productos que pedir",
        "productos_urgentes": "Productos urgentes",
        "agotar": "Qué se puede agotar",
        "llega": "El pedido de hoy llega el lunes {fecha}. Estos productos pueden faltar antes, aunque los pidas.",
        "que_mostrar": "Productos que se muestran",
        "ver_urgente": "Solo urgentes",
        "ver_en riesgo": "También en riesgo",
        "sin_avisos": "Esta semana no hay ninguno.",
        "pedir": "Qué hay que pedir",
        "pulsa": "Pulsa un producto para ver por qué se pide esa cantidad y probar con otra.",
        "f_mostrar": "Qué productos ver",
        "ayuda": "Ayuda",
        "ayuda_titulo": "Qué muestra cada botón",
        "ayuda_todo": "Todos los productos que hay que pedir esta semana.",
        "ayuda_aviso": "Los que se pueden agotar antes de que llegue el pedido: los urgentes y los que están en riesgo.",
        "ayuda_gasto": "Los que más dinero suman en el pedido, hasta llegar al 80 % del coste. Revisando estos controlas la mayor parte del gasto.",
        "ayuda_cambian": "Los 50 en los que más sube o baja el dinero que se gasta respecto a la semana anterior. Incluye los que dejan de pedirse.",
        "ayuda_descarga": "La descarga lleva siempre el pedido completo.",
        "filtro_todo": "Todo",
        "filtro_aviso": "Con aviso",
        "filtro_gasto": "Mayor gasto",
        "filtro_cambian": "Los que más cambian",
        "n_todo": "{n} productos, de más a menos coste.",
        "n_aviso": "{n} productos urgentes o en riesgo que hay que pedir.",
        "n_gasto": "{n} productos que, juntos, suman el 80 % del coste.",
        "n_cambian": "Los {n} productos en los que más cambia el gasto respecto a la semana anterior.",
        "buscar": "Buscar un producto",
        "buscar_ejemplo": "Escribe su nombre en inglés, por ejemplo: lunch bag",
        "descargar": "Descargar el pedido",
        "archivo": "pedido",
        "producto": "Producto",
        "codigo": "Código",
        "hay": "Tienes",
        "hay_ayuda": "Unidades en el almacén ese lunes.",
        "espera": "Previsto (1 semana)",
        "espera_ayuda": "Lo que se venderá antes de que llegue el pedido, según la previsión. Es la cifra central: la mitad de las veces se vende más.",
        "alta": "Si se vende mucho",
        "alta_ayuda": "Unas ventas altas para esa semana. Se supera alrededor de 1 de cada 5 veces.",
        "se_pide": "Se pide",
        "se_pide_ayuda": "Tiene que cubrir dos semanas y lleva un extra, por eso es mayor que lo previsto para una.",
        "anterior": "Pedido anterior",
        "diferencia_coste": "Diferencia (£)",
        "diferencia_coste_ayuda": "Lo que cuesta pedirlo esta semana menos lo que costó la anterior.",
        "anterior_ayuda": "Lo que se pidió el lunes anterior.",
        "coste": "Coste (£)",
        "coste_ayuda": "A precio de compra, que es un supuesto.",
        "por_que": "Por qué se pide esta cantidad",
        "cubrir": "Lo que haya tiene que durar dos semanas: hasta que llegue el pedido de hoy y, después, el de la semana que viene.",
        "no_se_pide": "Según la previsión hay suficiente, así que esta semana no se pide.",
        "c_prevision": "Previsto para 2 semanas",
        "c_colchon": "Extra, por si se vende más",
        "c_nivel": "Queremos tener",
        "c_stock": "Tienes",
        "c_pedido": "Se pide",
        "f_coste": "**Coste:** {coste}, a {unitario} la unidad.",
        "f_fiabilidad": "**Fiabilidad de la previsión:** {fiabilidad}. Entre marzo y septiembre falló {desvio} unidades por cada 100 vendidas.",
        "f_aviso": "**Aviso:** {aviso}.",
        "g_titulo": "Ventas por semana",
        "g_vendido": "Vendido",
        "g_previsto": "Previsto",
        "g_alta": "Si se vende mucho",
        "g_alt": "Ventas semanales anteriores y previsión de {producto}",
        "g_semana": "Semana del",
        "g_unidades": "Unidades",
        "otra": "¿Y si pido otra cantidad?",
        "otra_cantidad": "Unidades que pedir",
        "o_coste": "Coste",
        "o_dura": "Da para",
        "o_semanas": "{n} semanas",
        "o_basta": "Probabilidad de que baste para 2 semanas",
        "o_nota": "Es solo una prueba: no cambia el pedido ni la descarga.",
        "s_titulo": "De qué tienes demasiado",
        "s_intro": "Productos con más unidades de las que harían falta para dos semanas, incluido el extra. Pulsa uno para ver sus ventas.",
        "s_stock": "Valor del almacén",
        "s_exceso": "Valor de lo que sobra",
        "s_productos": "Productos con de más",
        "s_sobran": "Sobran",
        "s_sobran_ayuda": "Unidades por encima de lo que queremos tener.",
        "s_valor": "Valor (£)",
        "s_previsto": "Previsto (2 semanas)",
        "s_ninguno": "Esta semana no sobra nada.",
        "s_uso": "Sirve para decidir qué dejar de comprar o qué poner en oferta. Es dinero parado, no un ahorro. La previsión solo mira dos semanas: no calcula qué sobrará después de Navidad.",
        "a_titulo": "¿Te puedes fiar de la web?",
        "a_intro": "Aquí se compara lo que decía la web cada lunes con lo que pasó después, en las {n} semanas.",
        "a_avisos": "¿Aciertan los avisos?",
        "a_avisos_texto": "Cuando avisa de «urgente», el producto se agotó **{si} de {total} veces**. Pero no lo ve todo: de las {faltas} faltas, {sin} fueron de productos sin aviso.",
        "a_col_veces": "Veces",
        "a_col_falto": "Se agotó",
        "a_col_100": "De cada 100",
        "a_prevision": "¿Acierta con las ventas?",
        "a_prevision_texto": "Se queda corta: en total se vendió un **{mas} % más** de lo previsto. Por eso cada pedido lleva un extra.",
        "a_g_alt": "Unidades previstas y vendidas cada semana",
        "a_regla": "¿Es mejor que una cuenta sencilla?",
        "a_regla_texto": "Se compara con una regla simple: pedir según la media de las 6 últimas semanas, con el mismo extra para todos los productos. Son las 12 semanas de la simulación, contando la primera, que empieza con el almacén lleno.",
        "a_web": "La web",
        "a_simple": "Regla simple",
        "a_r_stock": "Valor medio del almacén",
        "a_r_semanas": "Semanas sin faltas",
        "a_r_unidades": "Unidades servidas",
        "a_r_coste": "Coste de guardar y de lo no vendido",
        "a_regla_fin": "La web necesita un {menos} % menos de stock y falla menos semanas, pero cuando falla deja sin servir más unidades. El coste total es casi igual.",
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
        "t_pedido": "Order",
        "t_sobra": "Overstock",
        "t_acierta": "Does it get it right?",
        "que_semana_anterior": "vs previous week",
        "diferencia": "Below each figure, the difference from the previous week.",
        "entran_salen": "{entran} products were not ordered the previous week, and {salen} are no longer ordered.",
        "coste_pedido": "Order cost",
        "unidades": "Units",
        "productos_pedir": "Products to order",
        "productos_urgentes": "Urgent products",
        "agotar": "What may run out",
        "llega": "Today's order arrives on Monday {fecha}. These products may run out before then, even if you order them.",
        "que_mostrar": "Products shown",
        "ver_urgente": "Urgent only",
        "ver_en riesgo": "Also at risk",
        "sin_avisos": "There are none this week.",
        "pedir": "What to order",
        "pulsa": "Click a product to see why that amount is ordered and to try a different one.",
        "f_mostrar": "Which products to show",
        "ayuda": "Help",
        "ayuda_titulo": "What each button shows",
        "ayuda_todo": "All the products to order this week.",
        "ayuda_aviso": "Those that may run out before the order arrives: urgent and at risk.",
        "ayuda_gasto": "Those that take up most of the money in the order, up to 80% of the cost. Checking these covers most of the spending.",
        "ayuda_cambian": "The 50 whose spending goes up or down most compared with the previous week. It includes those no longer ordered.",
        "ayuda_descarga": "The download always contains the full order.",
        "filtro_todo": "All",
        "filtro_aviso": "With a warning",
        "filtro_gasto": "Highest spending",
        "filtro_cambian": "Biggest changes",
        "n_todo": "{n} products, from highest to lowest cost.",
        "n_aviso": "{n} urgent or at-risk products to order.",
        "n_gasto": "{n} products that together add up to 80% of the cost.",
        "n_cambian": "The {n} products whose spending changes most compared with the previous week.",
        "buscar": "Find a product",
        "buscar_ejemplo": "Type its name, for example: lunch bag",
        "descargar": "Download the order",
        "archivo": "order",
        "producto": "Product",
        "codigo": "Code",
        "hay": "In stock",
        "hay_ayuda": "Units in the warehouse that Monday.",
        "espera": "Forecast (1 week)",
        "espera_ayuda": "What will be sold before the order arrives, according to the forecast. It is the middle figure: half of the time more is sold.",
        "alta": "If sales are high",
        "alta_ayuda": "High sales for that week. They are exceeded about 1 time in 5.",
        "se_pide": "To order",
        "se_pide_ayuda": "It has to cover two weeks and includes some extra, so it is higher than the one-week forecast.",
        "anterior": "Previous order",
        "diferencia_coste": "Difference (£)",
        "diferencia_coste_ayuda": "What it costs to order this week minus what it cost the previous one.",
        "anterior_ayuda": "What was ordered the previous Monday.",
        "coste": "Cost (£)",
        "coste_ayuda": "At purchase cost, which is an assumption.",
        "por_que": "Why this amount is ordered",
        "cubrir": "Stock has to last two weeks: until today's order arrives and then until next week's does.",
        "no_se_pide": "According to the forecast there is enough, so nothing is ordered this week.",
        "c_prevision": "Forecast for 2 weeks",
        "c_colchon": "Extra, in case more is sold",
        "c_nivel": "We want to have",
        "c_stock": "In stock",
        "c_pedido": "To order",
        "f_coste": "**Cost:** {coste}, at {unitario} per unit.",
        "f_fiabilidad": "**Forecast reliability:** {fiabilidad}. Between March and September it was off by {desvio} units for every 100 sold.",
        "f_aviso": "**Warning:** {aviso}.",
        "g_titulo": "Sales per week",
        "g_vendido": "Sold",
        "g_previsto": "Forecast",
        "g_alta": "If sales are high",
        "g_alt": "Previous weekly sales and forecast for {producto}",
        "g_semana": "Week of",
        "g_unidades": "Units",
        "otra": "What if I order a different amount?",
        "otra_cantidad": "Units to order",
        "o_coste": "Cost",
        "o_dura": "Lasts",
        "o_semanas": "{n} weeks",
        "o_basta": "Chance that it is enough for 2 weeks",
        "o_nota": "This is only a test: it does not change the order or the download.",
        "s_titulo": "What you have too much of",
        "s_intro": "Products with more units than two weeks would need, extra included. Click one to see its sales.",
        "s_stock": "Warehouse value",
        "s_exceso": "Value of the overstock",
        "s_productos": "Overstocked products",
        "s_sobran": "Too many",
        "s_sobran_ayuda": "Units above what we want to have.",
        "s_valor": "Value (£)",
        "s_previsto": "Forecast (2 weeks)",
        "s_ninguno": "Nothing is overstocked this week.",
        "s_uso": "It helps to decide what to stop buying or put on offer. It is money tied up, not a saving. The forecast only looks two weeks ahead: it does not work out what will be left over after Christmas.",
        "a_titulo": "Can you trust this site?",
        "a_intro": "This compares what the site said each Monday with what happened afterwards, over the {n} weeks.",
        "a_avisos": "Are the warnings right?",
        "a_avisos_texto": "When it says \"urgent\", the product ran out **{si} out of {total} times**. But it does not see everything: of the {faltas} times something ran out, {sin} were products without a warning.",
        "a_col_veces": "Times",
        "a_col_falto": "Ran out",
        "a_col_100": "Out of 100",
        "a_prevision": "Does it get sales right?",
        "a_prevision_texto": "It falls short: in total, **{mas}% more** was sold than forecast. That is why every order includes some extra.",
        "a_g_alt": "Units forecast and sold each week",
        "a_regla": "Is it better than a rule of thumb?",
        "a_regla_texto": "It is compared with a simple rule: order according to the average of the last 6 weeks, with the same extra for every product. It covers the 12 weeks of the simulation, including the first one, which starts with a full warehouse.",
        "a_web": "This site",
        "a_simple": "Simple rule",
        "a_r_stock": "Average warehouse value",
        "a_r_semanas": "Weeks without shortages",
        "a_r_unidades": "Units served",
        "a_r_coste": "Cost of storage and lost sales",
        "a_regla_fin": "This site needs {menos}% less stock and falls short in fewer weeks, but when it does, more units go unserved. The total cost is almost the same.",
        "pie": (
            "Portfolio project by Sergio. [Code and methodology (in Spanish)]({repo}). Data: Chen, D. "
            "(2012), [Online Retail II]({datos}), UCI Machine Learning Repository, licensed under "
            "[CC BY 4.0]({licencia}), cleaned and adapted."
        ),
    },
}

ETIQUETAS = {
    "es": {"urgente": "🔴 Urgente", "en riesgo": "🟠 En riesgo", "ninguno": "ninguno", "sin aviso": "Sin aviso"},
    "en": {
        "urgente": "🔴 Urgent",
        "en riesgo": "🟠 At risk",
        "ninguno": "none",
        "sin aviso": "No warning",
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
        "The amount for each product is a guide: if the calculation is repeated, it can change a lot. "
        "The totals are stable."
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


def probabilidad(idioma, original):
    """«entre el 80 % y el 90 %», «95 % o más» o «menos del 50 %», en el idioma elegido."""
    if idioma == "es":
        return original
    n = re.findall(r"\d+", original)
    if len(n) == 2:
        return f"between {n[0]}% and {n[1]}%"
    return f"less than {n[0]}%" if original.startswith("menos") else f"{n[0]}% or more"


def fecha_corta(idioma, dia):
    dia = pd.Timestamp(dia)
    return f"{dia.day} {MESES[idioma][dia.month - 1][:3]}"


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
