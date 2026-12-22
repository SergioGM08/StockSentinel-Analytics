"""Web del pedido semanal, en español e inglés. Uso, desde la raíz: streamlit run app/app.py

Solo muestra lo que devuelven las consultas de consultas.py: aquí no se calcula ninguna cifra.
"""
from functools import partial

import pandas as pd
import streamlit as st

import i18n
from consultas import SIGNIFICADO, SIMULADO, Tienda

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


@st.cache_resource
def cargar():
    return Tienda.cargar()


# --- Por qué se pide un producto ------------------------------------------------------------------


def explicar(codigo, semana):
    r = tienda.explicar_pedido(codigo, semana)
    d = r["datos"]
    st.markdown(f"#### {d['nombre']}")
    st.markdown(_("cubrir"))
    cuenta = [
        (_("c_prevision"), numero(d["prevision_2_semanas"])),
        (_("c_colchon"), f"+ {numero(d['colchon'])}"),
        (f"**{_('c_nivel')}**", f"**{numero(d['nivel_objetivo'])}**"),
        (_("c_stock"), f"− {numero(d['stock'])}"),
        (f"**{_('c_pedido')}**", f"**{numero(d['pedido'])}**"),
    ]
    st.markdown(
        f"| {_('unidades')} | |\n|:--|--:|\n" + "\n".join(f"| {t} | {n} |" for t, n in cuenta)
    )
    if not d["pedido"]:
        st.markdown(_("no_se_pide"))
    ficha = [
        _("f_coste", coste=libras(d["coste"], 2), unitario=libras(d["coste_unitario"], 2)),
        _("f_media", media=numero(d["venta_media_6_semanas"], 1)),
        _("f_fiabilidad", fiabilidad=etiqueta(d["fiabilidad"])),
        _("f_aviso", aviso=etiqueta(d["aviso"])),
    ]
    st.markdown("\n".join(f"- {linea}" for linea in ficha))
    for aviso in r["avisos"]:
        st.caption(frase(aviso))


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


def tabla_productos(filas, columnas, clave):
    """Tabla con los títulos y ayudas de `columnas`. Al pulsar una celda se explica ese pedido."""
    codigos = [f["codigo_producto"] for f in filas]
    t = pd.DataFrame(filas)[list(columnas)]
    # Con este formato los números siguen el idioma elegido y las columnas se ordenan como números.
    formato = {c: partial(numero, decimales=2 if c == "coste" else 0) for c in t.select_dtypes("number")}
    st.dataframe(
        t.style.format(formato),
        hide_index=True,
        height="content" if len(t) <= 15 else 460,
        column_config={
            c: st.column_config.Column(_(titulo), help=ayuda and _(ayuda), pinned=c == "nombre")
            for c, (titulo, ayuda) in columnas.items()
        },
        key=clave,
        on_select=lambda: al_elegir(clave, codigos),
        selection_mode="single-cell",
    )


# --- Página ---------------------------------------------------------------------------------------

st.set_page_config(page_title="StockSentinel", page_icon="📦", layout="wide")
st.html("""<style>
[data-testid="stMainBlockContainer"] {max-width: 1100px; padding-top: 3rem;}
[data-testid="stElementContainer"]:has(> [data-testid="stHtml"] script) {display: none;}
</style>""")

tienda = cargar()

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
r = tienda.ver_pedido(semana, limite=None)
d = r["datos"]

resumen = {
    "coste_pedido": libras(d["coste"]),
    "unidades": numero(d["unidades"]),
    "productos_pedir": numero(d["productos"]),
    "productos_urgentes": numero(d["productos_urgentes"]),
}
# De dos en dos, para que en el móvil queden dos por fila.
for mitad, claves in zip(st.columns(2), [list(resumen)[:2], list(resumen)[2:]]):
    with mitad.container(horizontal=True):
        for clave in claves:
            st.metric(_(clave), resumen[clave], border=True)

with st.container(border=True):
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
    en_direccion = {"semana": f"{semana:%Y-%m-%d}", "riesgo": "1" if ver == "en riesgo" else None}
    for parametro, valor in en_direccion.items():
        if valor:
            st.query_params[parametro] = valor
        else:
            st.query_params.pop(parametro, None)
    listas = {"urgente": d["urgentes"]}
    if ver == "en riesgo":
        listas["en riesgo"] = d["en_riesgo"]
    for aviso, productos in listas.items():
        st.markdown(f"{etiqueta(aviso)} ({len(productos)}): {frase(SIGNIFICADO[aviso])}")
    avisados = [{**f, "aviso": etiqueta(f["aviso"])} for lista in listas.values() for f in lista]
    if avisados:
        tabla_productos(
            avisados,
            {
                "nombre": ("producto", None),
                "aviso": ("aviso", None),
                "stock": ("hay", "hay_ayuda"),
                "prevision_1_semana": ("espera", "espera_ayuda"),
                "venta_alta_1_semana": ("alta", "alta_ayuda"),
                "pedido": ("se_pide", "se_pide_ayuda"),
            },
            f"avisos-{semana:%Y%m%d}-{ver}",
        )
    else:
        st.markdown(_("sin_avisos"))

with st.container(border=True):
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
    columnas = {
        "nombre": ("producto", None),
        "codigo_producto": ("codigo", None),
        "stock": ("hay", "hay_ayuda"),
        "pedido": ("se_pide", "se_pide_ayuda"),
        "coste": ("coste", "coste_ayuda"),
    }
    tabla_productos(r["tabla"], columnas, f"pedido-{semana:%Y%m%d}")
    archivo = pd.DataFrame(r["tabla"])[list(columnas)]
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
    # El primer aviso, el de la simulación, ya está arriba.
    for aviso in r["avisos"][1:]:
        st.caption(frase(aviso))

st.caption(_("pie", **ENLACES))

if codigo := st.session_state.pop("explicar", None):
    st.dialog(_("por_que"), width="medium", on_dismiss=al_cerrar)(explicar)(codigo, semana)
