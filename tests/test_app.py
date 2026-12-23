"""La web enseña las cifras de las consultas, en los dos idiomas."""
import string
import sys
from pathlib import Path

import pytest

# Streamlit no está en las dependencias del análisis: GitHub pasa estos tests con las de la web.
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))
import consultas as c  # noqa: E402
import i18n  # noqa: E402


@pytest.fixture(scope="module")
def tienda():
    return c.Tienda.cargar()


@pytest.fixture
def web():
    at = AppTest.from_file(str(RAIZ / "app" / "app.py"), default_timeout=60).run()
    assert not at.exception
    return at


def cifras(at):
    """Las cuatro del resumen; detrás van las de la pestaña de lo que sobra."""
    return [m.value for m in at.metric][:4]


def avisos(at):
    return [nombre.split()[0] for nombre in at.dataframe[0].value["nombre"]]


def test_se_abre_en_espanol_en_la_ultima_semana_y_con_los_urgentes(web):
    assert web.title[0].value == "Pedido de la semana"
    assert cifras(web) == ["72.441 £", "68.363", "603", "12"]
    assert web.selectbox(key="semana").value.strftime("%Y-%m-%d") == "2011-11-28"
    assert avisos(web) == ["🔴"] * 12
    assert len(web.dataframe[1].value) == 603
    assert web.info[0].value == c.SIMULADO


def test_el_interruptor_anade_los_que_estan_en_riesgo(web):
    web.segmented_control(key="ver").set_value("en riesgo").run()
    assert avisos(web) == ["🔴"] * 12 + ["🟠"] * 31
    assert cifras(web)[3] == "12"
    textos = " ".join(m.value for m in web.markdown)
    assert all(significado in textos for significado in c.SIGNIFICADO.values())


def test_en_ingles_cambian_los_textos_y_no_los_datos(web):
    nombres = web.dataframe[1].value["nombre"].tolist()
    web.segmented_control(key="ver").set_value("en riesgo")
    web.selectbox(key="semana").select_index(5).run()
    antes = web.dataframe[1].value
    web.segmented_control(key="lang").set_value("en").run()
    assert not web.exception
    assert web.title[0].value == "This week's order"
    # Se conservan la semana y el interruptor.
    assert web.dataframe[1].value.equals(antes)
    assert set(avisos(web)) == {"🔴", "🟠"}
    assert any("🟠 At risk" in m.value for m in web.markdown)
    web.selectbox(key="semana").select_index(0).run()
    assert cifras(web) == ["£72,441", "68,363", "603", "12"]
    assert web.dataframe[1].value["nombre"].tolist() == nombres


@pytest.mark.parametrize("idioma", i18n.IDIOMAS)
def test_todas_las_semanas_con_pedido_se_abren(web, tienda, idioma):
    web.segmented_control(key="lang").set_value(idioma)
    semanas = web.selectbox(key="semana").options
    assert len(semanas) == len(tienda.semanas) - 1  # la primera no pide nada
    for i, semana in enumerate(tienda.semanas[:0:-1]):
        web.selectbox(key="semana").select_index(i).run()
        assert not web.exception
        d = tienda.ver_pedido(semana)["datos"]
        assert cifras(web) == [
            i18n.libras(idioma, d["coste"]),
            i18n.numero(idioma, d["unidades"]),
            i18n.numero(idioma, d["productos"]),
            i18n.numero(idioma, d["productos_urgentes"]),
        ]


@pytest.mark.parametrize("idioma", i18n.IDIOMAS)
@pytest.mark.parametrize("codigo, semana", [("20726", 10), ("15034", 0)])
def test_al_buscar_un_producto_se_explica_su_pedido(web, tienda, idioma, codigo, semana):
    web.segmented_control(key="lang").set_value(idioma)
    web.selectbox(key="semana").select_index(semana).run()
    web.selectbox(key="buscar").set_value(codigo).run()
    assert not web.exception
    d = tienda.explicar_pedido(codigo, tienda.semanas[:0:-1][semana])["datos"]
    textos = " ".join(m.value for m in web.markdown)
    assert d["nombre"] in textos
    for clave in ("nivel_objetivo", "pedido"):
        assert f"**{i18n.numero(idioma, d[clave])}**" in textos
    assert (i18n.texto(idioma, "no_se_pide") in textos) == (d["pedido"] == 0)


def test_la_cuenta_de_la_explicacion_cuadra_en_todos_los_productos(tienda):
    """La web enseña previsión + colchón − stock = pedido."""
    t = tienda.tabla
    assert ((t.objetivo_modelo - t.stock).clip(lower=0) == t.pedido).all()


def test_los_dos_idiomas_tienen_los_mismos_textos_y_huecos():
    huecos = lambda s: sorted(h for _, h, _, _ in string.Formatter().parse(s) if h)  # noqa: E731
    es, en = i18n.TEXTOS["es"], i18n.TEXTOS["en"]
    assert es.keys() == en.keys()
    assert all(huecos(es[k]) == huecos(en[k]) for k in es)


def test_se_abre_en_modo_oscuro(web):
    assert web.segmented_control(key="modo-dark").value == "dark"


def test_la_direccion_conserva_la_semana_y_los_avisos():
    """Cambiar entre modo oscuro y claro recarga la página."""
    at = AppTest.from_file(str(RAIZ / "app" / "app.py"), default_timeout=60)
    at.query_params["semana"] = "2011-10-24"
    at.query_params["riesgo"] = "1"
    at.run()
    assert not at.exception
    assert at.selectbox(key="semana").value.strftime("%Y-%m-%d") == "2011-10-24"
    assert cifras(at)[3] == "11" and len(at.dataframe[0].value) == 33


def test_una_semana_que_no_existe_en_la_direccion_abre_la_ultima():
    at = AppTest.from_file(str(RAIZ / "app" / "app.py"), default_timeout=60)
    at.query_params["semana"] = "2011-09-12"
    at.run()
    assert not at.exception and cifras(at)[2] == "603"


def test_filtros_del_pedido(web, tienda):
    esperado = {"aviso": 43, "gasto": 163, "cambian": 50, "todo": 603}
    for filtro, productos in esperado.items():
        web.segmented_control(key="filtro-True").set_value(filtro).run()
        assert not web.exception
        assert len(web.dataframe[1].value) == productos
    # El primer lunes con pedido no se puede comparar con el anterior.
    web.selectbox(key="semana").set_value(tienda.semanas[1]).run()
    assert not web.exception
    assert "cambian" not in web.segmented_control(key="filtro-False").options
    assert "pedido_anterior" not in web.dataframe[1].value
    assert not web.metric[0].delta


def test_probar_otra_cantidad_no_cambia_el_pedido(web, tienda):
    web.selectbox(key="buscar").set_value("22086").run()
    assert web.slider[0].value == 1903
    antes = web.dataframe[1].value
    web.selectbox(key="buscar").set_value("22086")
    web.slider[0].set_value(1400).run()
    assert not web.exception
    textos = " ".join(m.value for m in web.markdown)
    assert "entre el 80 % y el 90 %" in textos and "2.259,74 £" in textos
    assert web.dataframe[1].value.equals(antes)


@pytest.mark.parametrize(
    "original, ingles",
    [
        ("95 % o más", "95% or more"),
        ("menos del 50 %", "less than 50%"),
        ("entre el 80 % y el 90 %", "between 80% and 90%"),
    ],
)
def test_probabilidad_en_ingles(original, ingles):
    assert i18n.probabilidad("en", original) == ingles
    assert i18n.probabilidad("es", original) == original
