import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pedido as d
import prevision as p
import productos_nuevos as n
import viabilidad as v

SEMANAS = pd.date_range("2009-11-30", periods=100, freq="7D")
INICIO = SEMANAS[88]


@pytest.fixture
def ventas():
    """Seis productos regulares y cuatro que empiezan 13, 20, 30 y 40 semanas antes del inicio."""
    azar = np.random.default_rng(1)
    codigos = [f"R{i}" for i in range(6)] + ["N13", "N20", "N30", "N40"]
    unidades = pd.DataFrame(1.0 + azar.poisson(8, (100, 10)), SEMANAS, codigos)
    for codigo in codigos[6:]:
        unidades.loc[: SEMANAS[87 - int(codigo[1:])], codigo] = np.nan
    unidades.iloc[[4, 56]] = np.nan  # cierres de Navidad
    precio = pd.DataFrame(2.0, SEMANAS, codigos).where(unidades.notna()).ffill()
    return p.Ventas(unidades, (unidades / 2).round(), precio, np.zeros(10))


def test_clasificar_respeta_los_limites():
    def producto(historia, con_venta):
        serie = pd.Series(np.nan, SEMANAS)
        serie[INICIO - pd.Timedelta(weeks=historia) : INICIO - pd.Timedelta(weeks=1)] = 0.0
        serie[serie.dropna().index[:con_venta]] = 5.0
        return serie

    unidades = pd.DataFrame(
        {
            "regular": producto(53, 40),
            "nuevo_largo": producto(52, 39),
            "nuevo_corto": producto(13, 10),
            "sin_historia": producto(12, 12),
            "esporadico": producto(53, 39),
            "nuevo_esporadico": producto(13, 9),
        }
    )
    unidades["lanzado_despues"] = np.nan
    unidades.loc[INICIO:, "lanzado_despues"] = 50.0
    grupos = n.clasificar(unidades, INICIO)
    assert grupos == {"regulares": ["regular"], "nuevos": ["nuevo_largo", "nuevo_corto"]}


def test_preparar_quita_lo_posterior_y_no_repite_productos(ventas):
    periodo = n.preparar(ventas, INICIO - pd.Timedelta(weeks=1))
    assert len(periodo.lunes) == n.SEMANAS_PERIODO
    assert periodo.nuevos.unidades.index[-1] == periodo.lunes[-1]
    assert not set(periodo.nuevos.unidades) & set(periodo.regulares.unidades)


@pytest.mark.parametrize("horizonte", [1, 2])
def test_prever_da_cifra_a_todos_y_no_mira_al_futuro(ventas, horizonte):
    periodo = n.preparar(ventas, INICIO)
    primero = periodo.lunes[0]
    antes = n.prever(periodo, horizonte)
    assert list(antes.columns) == ["N13", "N20", "N30", "N40"]
    assert len(antes) == n.SEMANAS_PERIODO
    assert antes.notna().all().all()

    for tabla in (ventas.unidades, ventas.facturas, ventas.precio):
        tabla.loc[primero:] = 9999
    cambiado = n.preparar(ventas, INICIO)
    assert list(cambiado.nuevos.unidades) == list(antes.columns)
    pd.testing.assert_series_equal(cambiado.precio, periodo.precio)
    pd.testing.assert_frame_equal(antes.loc[[primero]], n.prever(cambiado, horizonte).loc[[primero]])


def test_la_media_usa_las_semanas_que_haya_desde_el_minimo():
    serie = pd.DataFrame({"a": [np.nan, 2.0, 4.0, 6.0], "b": [1.0] * 4}, SEMANAS[:4])
    assert p.media_previa(serie, 3).a.isna().all()
    assert p.media_previa(serie, 3, minimo=2).a.iloc[3] == 3.0


@pytest.mark.parametrize(
    ("politica", "stock", "servicio", "coste"),
    [("modelo", 91_934, 0.963, 31_629), ("regla", 101_050, 0.946, 32_773)],
)
def test_las_cifras_publicadas_salen_de_la_tabla_de_pedidos(politica, stock, servicio, coste):
    tabla = pd.read_parquet(v.RAIZ / "resultados" / "pedidos_nuevos.parquet")
    matriz = lambda c: tabla.pivot(index="semana", columns="codigo_producto", values=c)  # noqa: E731
    r = d.resumir(
        d.simular(matriz("ventas_reales"), matriz(f"objetivo_{politica}")), matriz("precio").iloc[0]
    )
    assert matriz("precio").shape == (12, 353)
    assert r["stock_medio"] == pytest.approx(stock, abs=1)
    assert r["servicio"] == pytest.approx(servicio, abs=0.0005)
    assert r["coste_total"] == pytest.approx(coste, abs=1)
