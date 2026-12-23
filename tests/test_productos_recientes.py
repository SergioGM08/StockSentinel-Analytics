import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pedido as d
import prevision as p
import productos_recientes as r
import viabilidad as v

SEMANAS = pd.date_range("2009-11-30", periods=100, freq="7D")
INICIO = SEMANAS[88]


@pytest.fixture
def ventas():
    """Seis regulares, un nuevo y tres recientes: 8 semanas antes, 3 antes y 2 después del inicio."""
    azar = np.random.default_rng(1)
    codigos = [f"R{i}" for i in range(6)] + ["N20", "ANTES8", "ANTES3", "DESPUES2", "TARDE"]
    unidades = pd.DataFrame(1.0 + azar.poisson(8, (100, 11)), SEMANAS, codigos)
    for codigo, primera in {"N20": 68, "ANTES8": 80, "ANTES3": 85, "DESPUES2": 90, "TARDE": 97}.items():
        unidades.iloc[:primera, codigos.index(codigo)] = np.nan
    unidades.iloc[[4, 56]] = np.nan  # cierres de Navidad
    precio = pd.DataFrame(2.0, SEMANAS, codigos).where(unidades.notna()).ffill()
    return p.Ventas(unidades, (unidades / 2).round(), precio, np.zeros(11))


def test_cada_producto_entra_al_reunir_seis_semanas(ventas):
    periodo = r.preparar(ventas, INICIO)
    assert set(periodo.candidatos.unidades) == {"ANTES8", "ANTES3", "DESPUES2", "TARDE"}
    assert periodo.entrada.to_dict() == {
        "ANTES8": INICIO, "ANTES3": SEMANAS[91], "DESPUES2": SEMANAS[96]
    }


def test_si_vende_poco_espera_a_cumplir_el_75_por_ciento():
    # Vende en las semanas 0, 3, 4, 5, 6 y 7: 4 de 6, 5 de 7 (71 %) y 6 de 8 (75 %).
    serie = pd.DataFrame({"a": [5.0, 0, 0, 5, 5, 5, 5, 5, 0, 0]}, SEMANAS[:10])
    assert r.cumple_entrada(serie).a.tolist() == [False] * 8 + [True, False]


@pytest.mark.parametrize("horizonte", [1, 2])
def test_prever_solo_desde_la_entrada_y_sin_mirar_al_futuro(ventas, horizonte):
    opciones = r.METODOS[r.METODO_ELEGIDO]
    periodo = r.preparar(ventas, INICIO)
    antes = r.prever(periodo, horizonte, **opciones)
    pd.testing.assert_frame_equal(antes.notna(), periodo.dentro, check_names=False)

    # El lunes 91 ya han entrado dos productos. Nada posterior puede cambiar su previsión.
    lunes = SEMANAS[91]
    for tabla in (ventas.unidades, ventas.facturas, ventas.precio):
        tabla.loc[lunes:] = tabla.loc[lunes:].where(tabla.loc[lunes:].isna(), 9999)
    despues = r.prever(r.preparar(ventas, INICIO), horizonte, **opciones)
    columnas = ["ANTES8", "ANTES3"]
    pd.testing.assert_frame_equal(antes.loc[:lunes, columnas], despues.loc[:lunes, columnas])


def test_la_simulacion_empieza_al_entrar():
    demanda = np.array([[4, 9], [8, 4], [1, 8]], float)
    niveles = np.array([[10, np.nan], [10, 10], [10, 10]])
    dentro = np.array([[True, False], [True, True], [True, True]])
    sim = r.simular(demanda, niveles, dentro)
    assert sim["demanda"][:, 1].tolist() == [0, 4, 8]  # lo vendido antes de entrar no cuenta
    assert sim["disponible"][:, 1].tolist() == [0, 10, 6]
    assert sim["perdidas"][:, 1].tolist() == [0, 0, 2]
    entero = d.simular(demanda[:, :1], niveles[:, :1])
    for medida, matriz in entero.items():
        np.testing.assert_array_equal(sim[medida][:, :1], matriz)


@pytest.mark.parametrize(
    ("politica", "stock", "servicio", "coste"),
    [("modelo", 37_607, 0.964, 6_809), ("regla", 40_833, 0.957, 6_757)],
)
def test_las_cifras_publicadas_salen_de_la_tabla_de_pedidos(politica, stock, servicio, coste):
    tabla = pd.read_parquet(v.RAIZ / "resultados" / "pedidos_recientes.parquet")
    matriz = lambda c: tabla.pivot(index="semana", columns="codigo_producto", values=c)  # noqa: E731
    niveles = matriz(f"objetivo_{politica}")
    sim = r.simular(matriz("ventas_reales"), niveles, niveles.notna())
    resumen = d.resumir(sim, tabla.groupby("codigo_producto").precio.first())
    assert niveles.shape == (12, 240)
    assert resumen["stock_medio"] == pytest.approx(stock, abs=1)
    assert resumen["servicio"] == pytest.approx(servicio, abs=0.0005)
    assert resumen["coste_total"] == pytest.approx(coste, abs=1)
