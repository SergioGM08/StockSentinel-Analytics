import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pedido as d
import prevision as p


@pytest.fixture
def ventas():
    azar = np.random.default_rng(1)
    semanas = pd.date_range("2009-11-30", periods=90, freq="7D")
    unidades = pd.DataFrame(azar.poisson(8, (90, 5)).astype(float), semanas, list("abcde"))
    unidades.iloc[[4, 56]] = np.nan  # cierres de Navidad
    facturas = (unidades / 2).round()
    precio = pd.DataFrame(2.0, semanas, unidades.columns)
    return p.Ventas(unidades, facturas, precio, np.zeros(5))


@pytest.mark.parametrize("horizonte", [1, 2])
def test_variables_no_miran_al_futuro(ventas, horizonte):
    lunes = ventas.unidades.index[80]
    antes, escala = p.variables(ventas, horizonte)
    for tabla in (ventas.unidades, ventas.facturas, ventas.precio):
        tabla.loc[lunes:] = 9999
    despues, escala_despues = p.variables(ventas, horizonte)
    hasta = slice(None, lunes)
    pd.testing.assert_frame_equal(antes.loc[hasta], despues.loc[hasta])
    pd.testing.assert_series_equal(escala.loc[hasta], escala_despues.loc[hasta])


@pytest.mark.parametrize("horizonte", [1, 2])
def test_prever_no_mira_al_futuro(ventas, horizonte):
    lunes = [ventas.unidades.index[80]]
    antes = p.prever(ventas, horizonte, lunes, min_child_samples=5)
    ventas.unidades.loc[lunes[0]:] = 9999
    pd.testing.assert_frame_equal(antes, p.prever(ventas, horizonte, lunes, min_child_samples=5))


def test_las_semanas_de_cierre_no_cuentan_en_la_media(ventas):
    esperado = ventas.unidades.iloc[[55, 54, 53, 52, 51, 50]].mean()
    media = p.media_previa(ventas.unidades, 6).iloc[57]
    np.testing.assert_allclose(media, esperado)


def test_wape_no_admite_casos_sin_prevision():
    real = pd.DataFrame({"a": [10.0, 10.0]})
    assert p.wape(real, pd.DataFrame({"a": [8.0, 11.0]})) == pytest.approx(0.15)
    with pytest.raises(ValueError):
        p.wape(real, pd.DataFrame({"a": [8.0, np.nan]}))


def test_simulacion_a_mano():
    # Objetivo 10. Semana 1: vende 4 y quedan 6. Semana 2: pide 4, vende 8 y pierde 2.
    # Semana 3: llegan 4 y pide 6.
    sim = d.simular([[4], [8], [1]], [[10], [10], [10]])
    assert sim["disponible"].ravel().tolist() == [10, 6, 4]
    assert sim["pedido"].ravel().tolist() == [0, 4, 6]
    assert sim["perdidas"].ravel().tolist() == [0, 2, 0]
    # Semana 2: 6 unidades se agotan en 6/8 de semana; media 3 durante ese tiempo.
    assert sim["medio"].ravel().tolist() == [8, 2.25, 3.5]


def test_calibrar_elige_el_menor_que_llega():
    curva = {1: {"servicio": 0.90}, 2: {"servicio": 0.95}, 3: {"servicio": 0.99}}
    assert d.calibrar(curva) == 2


def test_resumir():
    sim = d.simular([[4], [8], [0]], [[10], [10], [10]])
    r = d.resumir(sim, [2.0])
    assert r["servicio"] == 0.5
    assert r["unidades_servidas"] == pytest.approx(10 / 12)
    assert r["margen_perdido"] == pytest.approx(2 * 2 * (1 - d.COSTE))
