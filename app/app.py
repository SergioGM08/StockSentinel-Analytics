"""Web del pedido semanal, en español e inglés. Uso, desde la raíz: streamlit run app/app.py

Solo muestra lo que devuelven las consultas de consultas.py y panel.py: aquí no se calcula ninguna cifra.
Cada bloque es un `st.fragment`: al tocarlo solo se rehace ese bloque y no la página entera.
"""
from functools import partial

import altair as alt
import pandas as pd
import streamlit as st

import i18n
from consultas import SIGNIFICADO, SIMULADO, Tienda
from panel import Panel

ENLACES = {
    "repo": "https://github.com/SergioGM08/StockSentinel-Analytics",
    "datos": "https://doi.org/10.24432/C5CG6D",
    "licencia": "https://creativecommons.org/licenses/by/4.0/",
}

# Streamlit no deja elegir el modo inicial ni cambiarlo desde la página. Lo lee del navegador al
# cargar, de la clave que usa su propio menú: se escribe ahí y se recarga. La clave es interna de
# Streamlit, así que hay que comprobarla al subir de versión.
PONER_MODO = """<script>
try {
  const elegido = "%(elegido)s";
  if (elegido || !localStorage.getItem("modo-inicial-puesto")) {
    localStorage.setItem("modo-inicial-puesto", "1");
    localStorage.setItem(`stActiveTheme-${location.pathname}-v2`, JSON.stringify(elegido || "Dark"));
    if (elegido || "%(actual)s" === "light") location.reload();
  }
} catch (e) {}
</script>"""

# Validados para daltonismo sobre fondo claro y oscuro.
AZUL, NARANJA, NARANJA_SUAVE = "#338ced", "#e76624", "#f3b08d"


@st.cache_resource
def cargar():
    tienda = Tienda.cargar()
    return tienda, Panel.cargar(tienda)


# --- Gráficos -------------------------------------------------------------------------------------


def eje_unidades():
    """Eje con el punto o la coma de millar del idioma elegido."""
    millar = "." if idioma == "es" else ","
    return alt.Axis(tickCount=4, labelExpr=f"replace(format(datum.value, ',d'), ',', '{millar}')")


def grafico_producto(codigo, semana):
    """Ventas de las semanas anteriores y, en otro color, lo previsto para la que empieza."""
    v = panel.ventas(codigo, semana)
    vendido, previsto, alta = _("g_vendido"), _("g_previsto"), _("g_alta")
    barras = [(i18n.fecha_corta(idioma, s), vendido, u, u) for s, u in v["anteriores"]]
    esta = i18n.fecha_corta(idioma, semana)
    barras += [
        (esta, previsto, v["prevision"], v["prevision"]),
        (esta, alta, v["venta_alta"] - v["prevision"], v["venta_alta"]),
    ]
    t = pd.DataFrame(barras, columns=["semana", "tipo", "alto", "unidades"])
    t["orden"] = range(len(t))
    t["texto"] = t.unidades.map(numero)
    return (
        alt.Chart(t, height=250)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            x=alt.X("semana:N", sort=None, title=None, axis=alt.Axis(labelAngle=-45, labelOverlap=True)),
            y=alt.Y("alto:Q", title=None, axis=eje_unidades()),
            color=alt.Color(
                "tipo:N",
                title=None,
                scale=alt.Scale(domain=[vendido, previsto, alta], range=[AZUL, NARANJA, NARANJA_SUAVE]),
                legend=alt.Legend(orient="top", labelLimit=200, columns=1 if movil else 3),
            ),
            order="orden:Q",
            tooltip=[
                alt.Tooltip("semana:N", title=_("g_semana")),
                alt.Tooltip("tipo:N", title=" "),
                alt.Tooltip("texto:N", title=_("g_unidades")),
            ],
        )
    )


def grafico_balance(semanas):
    previsto, vendido = _("g_previsto"), _("g_vendido")
    t = pd.DataFrame(
        [(i18n.fecha_corta(idioma, f["semana"]), previsto, f["previsto"]) for f in semanas]
        + [(i18n.fecha_corta(idioma, f["semana"]), vendido, f["vendido"]) for f in semanas],
        columns=["semana", "tipo", "unidades"],
    )
    t["texto"] = t.unidades.map(numero)
    return (
        alt.Chart(t, height=260)
        .mark_line(point=alt.OverlayMarkDef(size=70), strokeWidth=2)
        .encode(
            x=alt.X("semana:N", sort=None, title=None, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("unidades:Q", title=None, scale=alt.Scale(zero=True), axis=eje_unidades()),
            color=alt.Color(
                "tipo:N",
                title=None,
                scale=alt.Scale(domain=[vendido, previsto], range=[AZUL, NARANJA]),
                legend=alt.Legend(orient="top"),
            ),
            tooltip=[
                alt.Tooltip("semana:N", title=_("g_semana")),
                alt.Tooltip("tipo:N", title=" "),
                alt.Tooltip("texto:N", title=_("g_unidades")),
            ],
        )
    )


# --- Ventana de un producto -----------------------------------------------------------------------


def explicar(codigo, semana):
    r = tienda.explicar_pedido(codigo, semana)
    d = r["datos"]
    st.markdown(f"#### {d['nombre']}")
    st.markdown(f"**{_('g_titulo')}**")
    st.altair_chart(grafico_producto(codigo, semana), alt=_("g_alt", producto=d["nombre"]))
    st.markdown(_("cubrir"))
    cuenta = [
        (_("c_prevision"), numero(d["prevision_2_semanas"])),
        (_("c_colchon"), f"+ {numero(d['colchon'])}"),
        (f"**{_('c_nivel')}**", f"**{numero(d['nivel_objetivo'])}**"),
        (_("c_stock"), f"− {numero(d['stock'])}"),
        (f"**{_('c_pedido')}**", f"**{numero(d['pedido'])}**"),
    ]
    st.markdown(tabla_texto([_("unidades"), ""], cuenta))
    if not d["pedido"]:
        st.markdown(_("no_se_pide"))
    ficha = [
        _("f_coste", coste=libras(d["coste"], 2), unitario=libras(d["coste_unitario"], 2)),
        _("f_fiabilidad", fiabilidad=etiqueta(d["fiabilidad"]), desvio=d["desvio_por_cada_100"]),
        _("f_aviso", aviso=etiqueta(d["aviso"])),
    ]
    st.markdown("\n".join(f"- {linea}" for linea in ficha))
    with st.container(border=True):
        probar_cantidad(codigo, semana, d)
    for aviso in r["avisos"]:
        st.caption(frase(aviso))


def probar_cantidad(codigo, semana, d):
    st.markdown(f"**{_('otra')}**")
    cantidad = st.slider(
        _("otra_cantidad"),
        0,
        max(2 * d["pedido"], d["nivel_objetivo"], 10),
        d["pedido"],
        key=f"cantidad-{codigo}-{semana:%Y%m%d}",
    )
    s = tienda.simular_cantidad(codigo, cantidad=cantidad, semana=semana)["datos"]["simulado"]
    dura = s["semanas_que_dura"]
    st.markdown(
        f"- **{_('o_coste')}:** {libras(s['coste'], 2)}\n"
        f"- **{_('o_dura')}:** {_('o_semanas', n=numero(dura, 1)) if dura is not None else '—'}\n"
        f"- **{_('o_basta')}:** "
        f"{i18n.probabilidad(idioma, s['probabilidad_de_que_baste'])}"
    )
    st.caption(_("o_nota"))


def tabla_texto(titulos, lineas):
    alineado = ["|:--"] + ["|--:"] * (len(titulos) - 1)
    return "\n".join(
        ["| " + " | ".join(titulos) + " |", "".join(alineado) + "|"]
        + ["| " + " | ".join(linea) + " |" for linea in lineas]
    )


def abrir_ventana(semana):
    """Se llama al final de cada bloque: abre la ventana si se acaba de elegir un producto en él."""
    if codigo := st.session_state.pop("explicar", None):
        st.dialog(_("por_que"), width="medium", on_dismiss=al_cerrar)(explicar)(codigo, semana)


def al_elegir(clave, codigos):
    """Guarda el producto de la celda pulsada, para abrir su explicación."""
    celdas = st.session_state[clave].selection.cells
    if celdas:
        st.session_state.explicar = codigos[celdas[0][0]]
        st.session_state.marcada = clave


def al_cerrar():
    """Desmarca la celda, para que pulsarla otra vez vuelva a abrir la explicación."""
    if clave := st.session_state.pop("marcada", None):
        st.session_state[clave] = {"selection": {"rows": [], "columns": [], "cells": []}}


def al_buscar():
    st.session_state.explicar = st.session_state.buscar
    st.session_state.buscar = None


def con_signo(formato, v):
    return ("+" if v > 0 else "−" if v < 0 else "") + formato(abs(v))


def tabla_productos(filas, columnas, clave):
    """Tabla con los títulos y ayudas de `columnas`. Al pulsar una celda se explica ese pedido."""
    codigos = [f["codigo_producto"] for f in filas]
    t = pd.DataFrame(filas)[list(columnas)]
    # Con este formato los números siguen el idioma elegido y las columnas se ordenan como números.
    decimales = {"coste": 2, "valor_exceso": 2}
    formato = {c: partial(numero, decimales=decimales.get(c, 0)) for c in t.select_dtypes("number")}
    if "diferencia" in t:
        formato["diferencia"] = partial(con_signo, partial(numero, decimales=2))
    # En el móvil el nombre se recorta, para que las cantidades se vean sin deslizar.
    anchos = {"nombre": 150, "diferencia": 100, "pedido": 80, "stock": 85, "exceso": 75} if movil else {}
    st.dataframe(
        t.style.format(formato),
        hide_index=True,
        height="content" if len(t) <= 15 else 460,
        column_config={
            c: st.column_config.Column(
                _(titulo), help=ayuda and _(ayuda), pinned=c == "nombre", width=anchos.get(c)
            )
            for c, (titulo, ayuda) in columnas.items()
        },
        key=clave,
        on_select=lambda: al_elegir(clave, codigos),
        selection_mode="single-cell",
    )


# --- Bloques --------------------------------------------------------------------------------------


@st.fragment
def bloque_avisos(semana, d):
    st.subheader(_("agotar"), anchor=False)
    st.markdown(_("llega", fecha=fecha(d["llega"], con_ano=False)))
    ver = st.segmented_control(
        _("que_mostrar"),
        ["urgente", "en riesgo"],
        default="en riesgo" if "riesgo" in st.query_params else "urgente",
        required=True,
        format_func=lambda v: _(f"ver_{v}"),
        key="ver",
        label_visibility="collapsed",
    )
    if ver == "en riesgo":
        st.query_params["riesgo"] = "1"
    else:
        st.query_params.pop("riesgo", None)
    listas = {"urgente": d["urgentes"]}
    if ver == "en riesgo":
        listas["en riesgo"] = d["en_riesgo"]
    for aviso, productos in listas.items():
        st.markdown(f"{etiqueta(aviso)} ({len(productos)}): {frase(SIGNIFICADO[aviso])}")
    avisados = [
        {**f, "nombre": f"{etiqueta(f['aviso']).split()[0]} {f['nombre']}"}
        for lista in listas.values()
        for f in lista
    ]
    if avisados:
        tabla_productos(
            avisados,
            {
                "nombre": ("producto", None),
                "stock": ("hay", "hay_ayuda"),
                "prevision_1_semana": ("espera", "espera_ayuda"),
                "venta_alta_1_semana": ("alta", "alta_ayuda"),
                "pedido": ("se_pide", "se_pide_ayuda"),
            },
            f"avisos-{semana:%Y%m%d}-{ver}",
        )
    else:
        st.markdown(_("sin_avisos"))
    abrir_ventana(semana)


@st.fragment
def bloque_pedido(semana, avisos):
    st.subheader(_("pedir"), anchor=False)
    st.markdown(_("pulsa"))
    st.selectbox(
        _("buscar"),
        sorted(tienda.nombres.index, key=tienda.nombres.get),
        index=None,
        format_func=lambda c: f"{tienda.nombres[c]} ({c})",
        placeholder=_("buscar_ejemplo"),
        key="buscar",
        on_change=al_buscar,
    )
    hay_anterior = panel.cambios(semana) is not None
    filtros = ["todo", "aviso", "gasto"] + (["cambian"] if hay_anterior else [])
    fila = st.container(horizontal=True)
    filtro = fila.segmented_control(
        _("f_mostrar"),
        filtros,
        default="todo",
        required=True,
        format_func=lambda f: _(f"filtro_{f}"),
        key=f"filtro-{hay_anterior}",
        label_visibility="collapsed",
    )
    with fila.popover(_("ayuda"), icon=":material/help:", type="tertiary"):
        st.markdown(f"**{_('ayuda_titulo')}**")
        st.markdown("\n".join(f"- **{_(f'filtro_{f}')}:** {_(f'ayuda_{f}')}" for f in filtros))
        st.caption(_("ayuda_descarga"))
    productos = panel.pedido(semana, filtro)
    st.markdown(_(f"n_{filtro}", n=numero(len(productos))))
    columnas = {
        "nombre": ("producto", None),
        "pedido": ("se_pide", "se_pide_ayuda"),
        "stock": ("hay", "hay_ayuda"),
        "coste": ("coste", "coste_ayuda"),
        "pedido_anterior": ("anterior", "anterior_ayuda"),
        "codigo_producto": ("codigo", None),
    }
    if not hay_anterior:
        del columnas["pedido_anterior"]
    if productos:
        visibles = columnas
        if filtro == "cambian":  # la diferencia, junto a las dos cantidades que la explican
            orden = ("nombre", "diferencia", "pedido", "pedido_anterior", "stock", "coste", "codigo_producto")
            todas = {**columnas, "diferencia": ("diferencia_coste", "diferencia_coste_ayuda")}
            visibles = {c: todas[c] for c in orden}
        tabla_productos(productos, visibles, f"pedido-{semana:%Y%m%d}-{filtro}")
    archivo = pd.DataFrame(panel.pedido(semana))[list(columnas)]
    archivo.columns = [_(titulo) for titulo, ayuda in columnas.values()]
    # Con los separadores de cada idioma, para que Excel lo abra en columnas.
    separadores = {"sep": ";", "decimal": ","} if idioma == "es" else {}
    st.download_button(
        _("descargar"),
        archivo.to_csv(index=False, **separadores).encode("utf-8-sig"),
        file_name=f"{_('archivo')}-{semana:%Y-%m-%d}.csv",
        mime="text/csv",
        on_click="ignore",
        icon=":material/download:",
    )
    for aviso in avisos:
        st.caption(frase(aviso))
    abrir_ventana(semana)


@st.fragment
def bloque_sobra(semana):
    r = tienda.resumen_tienda(semana, limite=None)
    d = r["datos"]
    st.subheader(_("s_titulo"), anchor=False)
    st.markdown(_("s_intro"))
    tarjetas(
        {
            "s_exceso": libras(d["valor_exceso"]),
            "s_productos": numero(d["productos_con_exceso"]),
            "s_stock": libras(d["valor_stock"]),
        }
    )
    # En este orden se lee la resta: tienes − queremos tener = sobran.
    columnas = {
        "nombre": ("producto", None),
        "stock": ("hay", "hay_ayuda"),
        "objetivo_modelo": ("c_nivel", None),
        "exceso": ("s_sobran", "s_sobran_ayuda"),
        "valor_exceso": ("s_valor", "coste_ayuda"),
        "prevision_2_semanas": ("s_previsto", None),
    }
    if movil:  # solo caben dos cifras: lo que sobra y lo que hay
        columnas = {c: columnas[c] for c in ("nombre", "exceso", *columnas)}
    if r["tabla"]:
        tabla_productos(
            r["tabla"],
            columnas,
            f"sobra-{semana:%Y%m%d}",
        )
    else:
        st.markdown(_("s_ninguno"))
    st.markdown(_("s_uso"))
    abrir_ventana(semana)


def bloque_acierta():
    b = panel.balance()
    avisos = b["avisos"]
    st.subheader(_("a_titulo"), anchor=False)
    st.markdown(_("a_intro", n=len(b["semanas"])))
    with st.container(border=True):
        st.markdown(f"#### {_('a_avisos')}")
        st.markdown(
            _(
                "a_avisos_texto",
                si=numero(avisos["urgente"]["faltaron"]),
                total=numero(avisos["urgente"]["veces"]),
                faltas=numero(b["faltas"]),
                sin=numero(avisos["ninguno"]["faltaron"]),
            )
        )
        lineas = [
            [
                etiqueta(aviso if aviso != "ninguno" else "sin aviso"),
                numero(f["veces"]),
                numero(f["faltaron"]),
                numero(100 * f["faltaron"] / f["veces"]),
            ]
            for aviso, f in avisos.items()
        ]
        st.markdown(tabla_texto(["", _("a_col_veces"), _("a_col_falto"), _("a_col_100")], lineas))
    with st.container(border=True):
        st.markdown(f"#### {_('a_prevision')}")
        st.markdown(_("a_prevision_texto", mas=b["vendido_de_mas"]))
        st.altair_chart(grafico_balance(b["semanas"]), alt=_("a_g_alt"))
    with st.container(border=True):
        c = tienda.resumen_tienda()["datos"]["comparacion_12_semanas"]
        st.markdown(f"#### {_('a_regla')}")
        st.markdown(_("a_regla_texto"))
        porcentaje = lambda v: numero(v, 1) + (" %" if idioma == "es" else "%")  # noqa: E731
        medidas = {
            "a_r_stock": ("stock_medio", libras),
            "a_r_semanas": ("semanas_sin_faltas", porcentaje),
            "a_r_unidades": ("unidades_servidas", porcentaje),
            "a_r_coste": ("coste_total", libras),
        }
        lineas = [
            [_(texto), formato(c["modelo"][m]), formato(c["regla"][m])]
            for texto, (m, formato) in medidas.items()
        ]
        st.markdown(tabla_texto(["", _("a_web"), _("a_simple")], lineas))
        st.markdown(_("a_regla_fin", menos=c["stock_liberado_porcentaje"]))


def tarjetas(cifras, cambios=None):
    """Cifras en fila; en el móvil, dos por línea."""
    cambios = cambios or {}
    with st.container(horizontal=True):
        for clave, valor in cifras.items():
            st.metric(
                _(clave),
                valor,
                delta=cambios.get(clave),
                delta_color="off",  # gastar más o menos no es bueno ni malo de por sí
                delta_arrow="off",
                delta_description=_("que_semana_anterior") if clave in cambios and not movil else None,
                border=True,
                width=155 if movil else "stretch",
            )


# --- Página ---------------------------------------------------------------------------------------

st.set_page_config(page_title="StockSentinel", page_icon="📦", layout="wide")
st.html("""<style>
[data-testid="stMainBlockContainer"] {max-width: 1100px; padding-top: 3rem;}
[data-testid="stElementContainer"]:has(> [data-testid="stHtml"] script) {display: none;}
@media (max-width: 640px) {[data-testid="stMetricValue"] {font-size: 1.6rem;}}
</style>""")

tienda, panel = cargar()
movil = "Mobi" in (st.context.headers.get("User-Agent") or "")

cabecera = st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute")
hueco_titulo = cabecera.container(width="content")
# El idioma queda en la dirección: un enlace con ?lang=EN abre la web en inglés.
interruptores = cabecera.container(horizontal=True, width="content")
idioma = interruptores.segmented_control(
    "Idioma / Language",
    list(i18n.IDIOMAS),
    default="es",
    required=True,
    format_func=i18n.IDIOMAS.get,
    key="lang",
    bind="query-params",
    label_visibility="collapsed",
)
_ = partial(i18n.texto, idioma)
fecha, numero, libras = (partial(f, idioma) for f in (i18n.fecha, i18n.numero, i18n.libras))
etiqueta, frase = partial(i18n.etiqueta, idioma), partial(i18n.frase, idioma)

modo = st.context.theme.type or "dark"
# La clave lleva el modo actual para que el interruptor siga también al menú de Streamlit.
elegido = interruptores.segmented_control(
    _("modo"),
    ["dark", "light"],
    default=modo,
    required=True,
    format_func=lambda m: _(f"modo_{m}"),
    key=f"modo-{modo}",
    label_visibility="collapsed",
)
st.html(
    PONER_MODO % {"elegido": elegido.capitalize() if elegido != modo else "", "actual": modo},
    unsafe_allow_javascript=True,
)

hueco_titulo.title(_("titulo"), anchor=False)
st.markdown(_("subtitulo"))
st.info(frase(SIMULADO), icon="🧪")

# La primera semana empieza con el almacén lleno y no pide nada: no se ofrece.
# La semana y los avisos elegidos quedan en la dirección: así no se pierden al recargar la página.
semanas = {f"{s:%Y-%m-%d}": s for s in tienda.semanas[:0:-1]}
pedida = st.query_params.get("semana")
semana = st.selectbox(
    _("semana"),
    list(semanas.values()),
    index=list(semanas).index(pedida) if pedida in semanas else 0,
    format_func=lambda s: _("lunes", fecha=fecha(s)),
    width=320,
    key="semana",
)
st.query_params["semana"] = f"{semana:%Y-%m-%d}"
r = tienda.ver_pedido(semana, limite=1)
d = r["datos"]

pestanas = st.tabs([_("t_pedido"), _("t_sobra"), _("t_acierta")], key="pestana")
with pestanas[0]:
    cambios = panel.cambios(semana)
    tarjetas(
        {
            "coste_pedido": libras(d["coste"]),
            "unidades": numero(d["unidades"]),
            "productos_pedir": numero(d["productos"]),
            "productos_urgentes": numero(d["productos_urgentes"]),
        },
        cambios
        and {
            "coste_pedido": con_signo(libras, cambios["coste"]),
            "unidades": con_signo(numero, cambios["unidades"]),
            "productos_pedir": con_signo(numero, cambios["productos"]),
            "productos_urgentes": con_signo(numero, cambios["urgentes"]),
        },
    )
    if cambios:
        if movil:  # no cabe dentro de cada cifra
            st.caption(_("diferencia"))
        st.markdown(
            _("entran_salen", entran=numero(cambios["entran"]), salen=numero(cambios["salen"]))
        )
    with st.container(border=True):
        bloque_avisos(semana, d)
    with st.container(border=True):
        # El primer aviso, el de la simulación, ya está arriba.
        bloque_pedido(semana, r["avisos"][1:])
with pestanas[1]:
    bloque_sobra(semana)
with pestanas[2]:
    bloque_acierta()

st.caption(_("pie", **ENLACES))
