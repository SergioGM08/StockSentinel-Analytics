"""Dibuja los gráficos del README a partir de resultados/examen_final.json, en español e inglés."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

import viabilidad as v  # noqa: E402

DESTINO = v.RAIZ / "docs" / "img"
FONDO, TINTA, GRIS, REJILLA = "#ffffff", "#191919", "#666666", "#e6e6e6"
COLOR = {"modelo": "#257de0", "regla": "#f47230"}
TEXTOS = {
    "es": {
        "modelo": "Modelo",
        "regla": "Regla simple",
        "media": "Media de 6 semanas",
        "titulo_error": "El modelo falla menos que la media de 6 semanas en las 12 semanas",
        "eje_error": "Unidades de error por cada 100 vendidas",
        "semana": "Semana del (2011)",
        "titulo_stock": "Para evitar las mismas faltas, el modelo necesita menos stock",
        "eje_stock": "Stock medio simulado, a precio de coste (miles de £)",
        "eje_servicio": "Semanas con ventas en las que no faltó nada",
        "elegido": "Los puntos grandes son los ajustes elegidos antes de la prueba.",
    },
    "en": {
        "modelo": "Model",
        "regla": "Simple rule",
        "media": "6-week average",
        "titulo_error": "The model beats the 6-week average in all 12 weeks",
        "eje_error": "Units of error per 100 units sold",
        "semana": "Week starting (2011)",
        "titulo_stock": "To avoid the same stockouts, the model needs less stock",
        "eje_stock": "Average simulated stock, at cost (£ thousand)",
        "eje_servicio": "Weeks with sales in which nothing ran out",
        "elegido": "Large dots are the settings chosen before the test.",
    },
}


def lienzo(titulo):
    fig, eje = plt.subplots(figsize=(9, 4.6), dpi=200, facecolor=FONDO)
    eje.set_title(titulo, loc="left", fontsize=13, color=TINTA, pad=14, weight="bold")
    eje.grid(axis="y", color=REJILLA, linewidth=0.8)
    eje.set_axisbelow(True)
    eje.spines[["top", "right", "left"]].set_visible(False)
    eje.spines["bottom"].set_color(REJILLA)
    eje.tick_params(colors=GRIS, length=0, labelsize=10)
    return fig, eje


def guardar(fig, nombre, idioma):
    sufijo = "" if idioma == "es" else f"_{idioma}"
    fig.tight_layout()
    fig.savefig(DESTINO / f"{nombre}{sufijo}.png")
    plt.close(fig)


def error_por_semana(examen, idioma):
    t = TEXTOS[idioma]
    datos = examen["prevision_1_semana"]["error_por_semana"]
    tabla = pd.DataFrame(datos, index=["regla", "modelo"]).T * 100
    tabla.index = pd.to_datetime(tabla.index)
    fig, eje = lienzo(t["titulo_error"])
    for serie, nombre in {"regla": t["media"], "modelo": t["modelo"]}.items():
        eje.plot(tabla.index, tabla[serie], color=COLOR[serie], linewidth=2, marker="o",
                 markersize=7, markeredgecolor=FONDO, markeredgewidth=1.5, label=nombre)
    eje.set_ylim(0, 80)
    eje.set_xticks(tabla.index)
    eje.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m" if idioma == "es" else "%m/%d"))
    eje.set_xlabel(t["semana"], color=GRIS)
    eje.set_ylabel(t["eje_error"], color=GRIS)
    eje.legend(frameon=False, loc="lower left", labelcolor=TINTA, ncols=2)
    guardar(fig, "prevision_error", idioma)


def stock_y_servicio(examen, idioma):
    t = TEXTOS[idioma]
    fig, eje = lienzo(t["titulo_stock"])
    for serie in ("regla", "modelo"):
        curva = pd.DataFrame(examen["curvas"][serie].values())
        curva = curva[curva.servicio.between(0.80, 0.975)]
        eje.plot(curva.servicio * 100, curva.stock_medio / 1000, color=COLOR[serie], linewidth=2,
                 label=t[serie])
        punto = examen["pedido_simulado"][serie]
        x, y = punto["servicio"] * 100, punto["stock_medio"] / 1000
        eje.plot(x, y, "o", color=COLOR[serie], markersize=11, markeredgecolor=FONDO,
                 markeredgewidth=2)
        lado = {"regla": (-10, 6, "right"), "modelo": (10, -14, "left")}[serie]
        eje.annotate(f"{y:.0f}", (x, y), xytext=lado[:2], textcoords="offset points", ha=lado[2],
                     color=TINTA, fontsize=11, weight="bold")
    eje.set_ylim(0, None)
    eje.set_xticks([80, 85, 90, 95])
    eje.xaxis.set_major_formatter(lambda x, _: f"{x:.0f} %" if idioma == "es" else f"{x:.0f}%")
    eje.set_xlabel(f"{t['eje_servicio']}\n{t['elegido']}", color=GRIS)
    eje.set_ylabel(t["eje_stock"], color=GRIS)
    eje.legend(frameon=False, loc="upper left", labelcolor=TINTA)
    guardar(fig, "stock_servicio", idioma)


def main():
    examen = json.loads((v.RAIZ / "resultados" / "examen_final.json").read_text(encoding="utf-8"))
    DESTINO.mkdir(parents=True, exist_ok=True)
    for idioma in TEXTOS:
        error_por_semana(examen, idioma)
        stock_y_servicio(examen, idioma)


if __name__ == "__main__":
    main()
