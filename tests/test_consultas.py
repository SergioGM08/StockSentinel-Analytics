"""Las consultas del asistente reproducen las cifras publicadas en la primera entrega.

Las cifras escritas a mano son las del README y docs/metodologia.md. Si un cambio las mueve, el test
falla aunque los archivos de resultados/ sean coherentes entre sí.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))
import consultas as c

WOODLAND = "20726"


@pytest.fixture(scope="module")
def archivos():
    leer = lambda n: pd.read_parquet(c.RESULTADOS / f"{n}.parquet")  # noqa: E731
    examen = json.loads((c.RESULTADOS / "examen_final.json").read_text(encoding="utf-8"))
    return leer("pedidos_prueba"), leer("previsiones_prueba"), leer("fiabilidad_producto"), examen


@pytest.fixture(scope="module")
def tienda(archivos):
    return c.Tienda(*archivos)


# --- Cifras de la primera entrega ---------------------------------------------------------------


def test_resumen_da_las_cifras_publicadas(tienda):
    r = tienda.resumen_tienda()["datos"]["comparacion_12_semanas"]
    assert r["modelo"] == {
        "stock_medio": 202_928,
        "semanas_sin_faltas": 94.9,
        "unidades_servidas": 94.3,
        "coste_total": 63_685,
    }
    assert r["regla"] == {
        "stock_medio": 255_728,
        "semanas_sin_faltas": 93.7,
        "unidades_servidas": 95.4,
        "coste_total": 63_107,
    }
    assert r["stock_liberado_porcentaje"] == 21
    assert r["stock_liberado"] == 52_800 and r["diferencia_de_coste_total"] == 578


@pytest.mark.parametrize("politica", ["modelo", "regla"])
def test_la_tabla_de_pedidos_lleva_al_resumen_publicado(archivos, politica):
    """Rehace los indicadores a partir de la tabla que leen las consultas, sin usar src/pedido.py."""
    pedidos, _, _, examen = archivos
    publicado = examen["pedido_simulado"][politica]
    ventas, faltas = pedidos.ventas_reales, pedidos[f"perdidas_{politica}"]
    servido = ventas - faltas
    dura = (servido / ventas.where(ventas > 0)).fillna(1)
    medio = (pedidos[f"disponible_{politica}"] - servido / 2) * dura
    stock = (medio * pedidos.coste_unitario).sum() / 12
    perdido = (faltas * (pedidos.precio - pedidos.coste_unitario)).sum()
    # La tabla guarda el precio con 4 decimales: queda a 1 o 2 £ de la cifra exacta.
    assert stock == pytest.approx(publicado["stock_medio"], abs=2)
    assert stock * 0.25 / 52 * 12 + perdido == pytest.approx(publicado["coste_total"], abs=2)
    assert (faltas[ventas > 0] == 0).mean() == pytest.approx(publicado["servicio"])
    assert 1 - faltas.sum() / ventas.sum() == pytest.approx(publicado["unidades_servidas"])


def test_las_previsiones_dan_el_error_publicado(archivos):
    pedidos, previsiones, _, examen = archivos
    t = pedidos.merge(previsiones, on=["semana", "codigo_producto"])
    assert len(t) == 11_772

    def error(real, prevision):
        return (real - prevision).abs().sum() / real.sum()

    una = examen["prevision_1_semana"]
    assert error(t.ventas_reales, t.p50_1s) == pytest.approx(una["error_modelo"], abs=1e-4)
    assert error(t.ventas_reales, t.media_6) == pytest.approx(una["error_media_6"], abs=1e-4)
    assert round(100 * error(t.ventas_reales, t.p50_1s)) == 53
    assert round(100 * error(t.ventas_reales, t.media_6)) == 58

    t = t.sort_values(["codigo_producto", "semana"])
    dos = t.ventas_reales + t.groupby("codigo_producto").ventas_reales.shift(-1)
    t, dos = t[dos.notna()], dos.dropna()
    assert len(t) == 10_791
    publicado = examen["prevision_2_semanas"]["error_modelo"]
    assert error(dos, t.p50_2s) == pytest.approx(publicado, abs=1e-4)


def test_lunch_bag_woodland_como_en_el_readme(tienda):
    r = tienda.explicar_pedido(WOODLAND, "2011-09-19")
    assert r["tabla"] == [
        {"metodo": "modelo", "nivel_objetivo": 730, "stock": 623, "pedido": 107},
        {"metodo": "regla simple", "nivel_objetivo": 1310, "stock": 1130, "pedido": 180},
    ]
    assert r["datos"]["prevision_2_semanas"] == 409 and r["datos"]["colchon"] == 730 - 409


# --- Las consultas cuadran con la tabla y entre sí ----------------------------------------------


def test_ver_pedido_suma_toda_la_tabla(tienda, archivos):
    pedidos = archivos[0]
    for semana in tienda.semanas:
        t = pedidos[pedidos.semana == semana]
        r = tienda.ver_pedido(semana, limite=None)
        assert r["datos"]["unidades"] == t.pedido_modelo.sum() == sum(f["pedido"] for f in r["tabla"])
        assert r["datos"]["coste"] == pytest.approx((t.pedido_modelo * t.coste_unitario).sum(), abs=0.01)
        assert r["datos"]["productos"] == len(r["tabla"]) == (t.pedido_modelo > 0).sum()


def test_el_limite_no_cambia_los_totales(tienda):
    corto, largo = tienda.ver_pedido(limite=3), tienda.ver_pedido(limite=None)
    assert len(corto["tabla"]) == corto["datos"]["productos_mostrados"] == 3
    assert corto["datos"]["coste"] == largo["datos"]["coste"]
    assert corto["tabla"] == largo["tabla"][:3]


def test_avisos_de_agotarse(tienda, archivos):
    semana = "2011-10-24"
    r = tienda.ver_pedido(semana)["datos"]
    listas = {"urgente": r["urgentes"], "en riesgo": r["en_riesgo"]}
    assert (len(r["urgentes"]), len(r["en_riesgo"])) == (11, 22)
    assert (r["productos_urgentes"], r["productos_en_riesgo"]) == (11, 22)
    assert set(r["significado"]) == set(listas)
    p = archivos[1]
    p = p[p.semana == semana].set_index("codigo_producto")
    vistos = set()
    for aviso, lista in listas.items():
        for f in lista:
            codigo = f["codigo_producto"]
            assert codigo not in vistos and f["aviso"] == aviso
            vistos.add(codigo)
            assert (f["stock"] < p.p50_1s[codigo]) == (aviso == "urgente")
            assert f["stock"] < p.p80_1s[codigo]
            assert tienda.explicar_pedido(codigo, semana)["datos"]["aviso"] == aviso
    assert tienda.explicar_pedido(WOODLAND, semana)["datos"]["aviso"] == "ninguno"


def test_resumen_del_lunes(tienda, archivos):
    t = archivos[0]
    t = t[t.semana == "2011-11-28"]
    r = tienda.resumen_tienda()["datos"]
    sobra = (t.disponible_modelo - t.objetivo_modelo).clip(lower=0)
    assert r["valor_stock"] == pytest.approx((t.disponible_modelo * t.coste_unitario).sum(), abs=0.01)
    assert r["valor_exceso"] == pytest.approx((sobra * t.coste_unitario).sum(), abs=0.01)
    assert r["productos_con_exceso"] == (sobra > 0).sum()


def test_fiabilidad_en_tres_grupos_iguales(tienda):
    t = tienda.tabla.drop_duplicates("codigo_producto")
    assert t.fiabilidad.value_counts().to_dict() == {"alta": 327, "media": 327, "baja": 327}
    assert t[t.fiabilidad == "alta"].error.max() <= t[t.fiabilidad == "baja"].error.min()
    lista = tienda.ver_prevision(orden="menos_fiables")["tabla"]
    assert all(f["fiabilidad"] == "baja" and f["pedido"] > 0 for f in lista)
    desvios = [f["desvio_por_cada_100"] for f in lista]
    assert desvios == sorted(desvios, reverse=True)


def test_prevision_ordenada_por_ventas(tienda):
    ventas = [f["prevision_2_semanas"] for f in tienda.ver_prevision(limite=None)["tabla"]]
    assert len(ventas) == 981 and ventas == sorted(ventas, reverse=True)


def test_los_cuantiles_no_se_cruzan(archivos):
    p = archivos[1]
    for columnas in (["p50_1s", "p80_1s", "p95_1s"], list(c.COBERTURA)):
        assert (np.diff(p[columnas].to_numpy(), axis=1) >= 0).all()


# --- Simulaciones -------------------------------------------------------------------------------


def test_pedir_la_mitad(tienda):
    r = tienda.simular_cantidad(WOODLAND, proporcion=0.5, semana="2011-09-19")["datos"]
    assert r["recomendado"]["pedido"] == 107
    assert r["recomendado"]["probabilidad_de_que_baste"] == "95 % o más"
    assert r["simulado"]["pedido"] == 54  # 53,5 se redondea hacia arriba
    assert r["simulado"]["stock_mas_pedido"] == 623 + 54
    assert r["simulado"]["probabilidad_de_que_baste"] == "entre el 90 % y el 95 %"


def test_cantidad_y_proporcion_dan_lo_mismo(tienda):
    a = tienda.simular_cantidad(WOODLAND, cantidad=54, semana="2011-09-19")
    assert a == tienda.simular_cantidad(WOODLAND, proporcion=0.5, semana="2011-09-19")


@pytest.mark.parametrize(
    "total, esperado",
    [
        (9, "menos del 50 %"),
        (10, "entre el 50 % y el 65 %"),
        (35, "entre el 80 % y el 90 %"),
        (50, "95 % o más"),
    ],
)
def test_cobertura(total, esperado):
    fila = {"p50_2s": 10, "p65_2s": 20, "p80_2s": 30, "p90_2s": 40, "p95_2s": 50}
    assert c.Tienda._cobertura(fila, total) == esperado


def test_simular_todo_el_pedido(tienda):
    igual = tienda.simular_cantidad(proporcion=1)["datos"]
    pedido = tienda.ver_pedido()["datos"]
    assert igual["recomendado"] == igual["simulado"]
    assert igual["recomendado"]["coste"] == pedido["coste"]
    assert igual["recomendado"]["productos_con_95_o_mas"] == igual["productos"] == pedido["productos"]
    nada = tienda.simular_cantidad(proporcion=0)["datos"]
    assert nada["simulado"]["coste"] == 0 and nada["diferencia_de_coste"] == -pedido["coste"]


# --- Buscar -------------------------------------------------------------------------------------


@pytest.mark.parametrize("texto", ["20726", "lunch bag woodland", "Woodland lunch bags"])
def test_buscar_encuentra_uno(tienda, texto):
    r = tienda.buscar_producto(texto)
    assert [f["codigo_producto"] for f in r["tabla"]] == [WOODLAND]
    assert not r["datos"]["son_aproximados"]


def test_buscar_ambiguo_devuelve_todos(tienda):
    assert tienda.buscar_producto("lunch bag")["datos"]["encontrados"] == 8
    # Dos códigos distintos con el mismo nombre: se distinguen por código y precio.
    iguales = tienda.buscar_producto("colouring pencils brown tube")["tabla"]
    assert {f["codigo_producto"] for f in iguales} == {"10133", "10135"}


def test_buscar_con_errata_o_sin_resultado(tienda):
    errata = tienda.buscar_producto("lunch bag wodland")
    assert errata["datos"]["son_aproximados"] and errata["tabla"][0]["codigo_producto"] == WOODLAND
    nada = tienda.buscar_producto("bicicleta")
    assert nada["datos"]["encontrados"] == 0 and nada["avisos"]


# --- Lo que no puede pasar ----------------------------------------------------------------------


def llamadas(t, semana):
    return [
        t.ver_pedido(semana, limite=None),
        t.explicar_pedido(WOODLAND, semana),
        t.simular_cantidad(WOODLAND, proporcion=0.5, semana=semana),
        t.simular_cantidad(proporcion=0.5, semana=semana),
        t.ver_prevision(semana=semana, limite=None),
        t.ver_prevision(WOODLAND, semana),
        t.resumen_tienda(semana, limite=None),
    ]


def test_ninguna_consulta_mira_al_futuro(tienda, archivos):
    """Cambiar las ventas de esa semana y todo lo posterior no cambia ninguna respuesta."""
    semana = pd.Timestamp("2011-10-24")
    pedidos, previsiones, fiabilidad, examen = (x.copy() for x in archivos)
    pedidos.loc[pedidos.semana >= semana, ["ventas_reales", "perdidas_modelo", "perdidas_regla"]] = 9999
    for tabla in (pedidos, previsiones):
        numeros = tabla.select_dtypes("number").columns
        tabla.loc[tabla.semana > semana, numeros] = 9999
    otra = c.Tienda(pedidos, previsiones, fiabilidad, examen)
    assert llamadas(otra, semana) == llamadas(tienda, semana)


def test_todas_avisan_de_que_es_simulado_y_sirven_como_json(tienda):
    for r in llamadas(tienda, None):
        assert c.SIMULADO in r["avisos"]
        json.dumps(r, allow_nan=False)
    assert c.NO_ES_AHORRO in tienda.resumen_tienda()["avisos"]


def test_primera_semana_avisa_de_que_no_hay_pedido(tienda):
    r = tienda.ver_pedido("2011-09-12")
    assert r["datos"]["unidades"] == 0 and r["tabla"] == [] and c.SIN_PEDIDO in r["avisos"]
    tienda.simular_cantidad(proporcion=0.5, semana="2011-09-12")


def test_cualquier_dia_vale_para_su_semana(tienda):
    assert tienda.ver_pedido("2011-10-27")["semana"] == "2011-10-24"
    assert tienda.ver_pedido()["semana"] == "2011-11-28"


@pytest.mark.parametrize(
    "consulta",
    [
        lambda t: t.ver_pedido("2012-01-02"),
        lambda t: t.ver_pedido("mañana por la tarde"),
        lambda t: t.ver_pedido(limite=0),
        lambda t: t.explicar_pedido("99999"),
        lambda t: t.ver_prevision(orden="otro"),
        lambda t: t.buscar_producto("  "),
        lambda t: t.simular_cantidad(WOODLAND),
        lambda t: t.simular_cantidad(WOODLAND, cantidad=10, proporcion=0.5),
        lambda t: t.simular_cantidad(WOODLAND, cantidad=-1),
        lambda t: t.simular_cantidad(WOODLAND, cantidad=1.5),
        lambda t: t.simular_cantidad(WOODLAND, cantidad=float("nan")),
        lambda t: t.simular_cantidad(cantidad=10),
    ],
)
def test_peticiones_imposibles_dan_un_error_claro(tienda, consulta):
    with pytest.raises(c.ErrorConsulta):
        consulta(tienda)
