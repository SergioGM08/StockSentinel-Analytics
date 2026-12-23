"""Lo que la web enseña además de las consultas."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))
import consultas as c  # noqa: E402
from panel import Panel  # noqa: E402

ULTIMA = "2011-11-28"
FILTROS = ("todo", "aviso", "gasto", "cambian")


def leer(nombre):
    return pd.read_parquet(c.RESULTADOS / f"{nombre}.parquet")


@pytest.fixture(scope="module")
def tienda():
    return c.Tienda.cargar()


@pytest.fixture(scope="module")
def panel(tienda):
    return Panel.cargar(tienda)


def test_el_historial_son_las_ventas_de_la_simulacion():
    juntas = leer("pedidos_prueba").merge(leer("historial_ventas"), on=["semana", "codigo_producto"])
    assert len(juntas) == 11_772 and (juntas.unidades == juntas.ventas_reales).all()


def test_el_grafico_solo_usa_semanas_anteriores(panel):
    for semana in panel.semanas:
        anteriores = [s for s, _ in panel.ventas("22086", semana)["anteriores"]]
        assert len(anteriores) == 12 and max(anteriores) == semana - pd.Timedelta(weeks=1)


def test_nada_del_pedido_mira_al_futuro(tienda, panel):
    """Cambiar las ventas de esa semana y las siguientes no cambia lo que se enseña de ese lunes."""
    semana = pd.Timestamp("2011-10-24")
    pedidos, historial = leer("pedidos_prueba"), leer("historial_ventas")
    pedidos.loc[pedidos.semana >= semana, ["ventas_reales", "perdidas_modelo"]] = 9999
    historial.loc[historial.semana >= semana, "unidades"] = 9999
    otro = Panel(tienda, pedidos, historial)
    assert otro.ventas("22086", semana) == panel.ventas("22086", semana)
    assert otro.cambios(semana) == panel.cambios(semana)
    assert all(otro.pedido(semana, f) == panel.pedido(semana, f) for f in FILTROS)


def test_el_pedido_es_el_de_la_consulta(tienda, panel):
    for semana in panel.semanas:
        consulta = tienda.ver_pedido(semana, limite=None)["tabla"]
        assert [{k: f[k] for k in consulta[0]} for f in panel.pedido(semana)] == consulta


def test_mayor_gasto_suma_el_80_por_ciento(panel):
    todo, gasto = panel.pedido(ULTIMA), panel.pedido(ULTIMA, "gasto")
    total = sum(f["coste"] for f in todo)
    assert gasto == todo[: len(gasto)]
    assert sum(f["coste"] for f in gasto) >= 0.8 * total > sum(f["coste"] for f in gasto[:-1])


def test_cambios_respecto_a_la_semana_anterior(tienda, panel):
    r = panel.cambios(ULTIMA)
    ahora, antes = (tienda.ver_pedido(s)["datos"] for s in (ULTIMA, "2011-11-21"))
    assert r["coste"] == pytest.approx(ahora["coste"] - antes["coste"], abs=0.02)
    assert r["productos"] == ahora["productos"] - antes["productos"] == r["entran"] - r["salen"]
    assert (r["entran"], r["salen"], r["urgentes"]) == (123, 127, -6)
    assert panel.cambios(panel.semanas[0]) is None


def test_diferencia_de_gasto_con_la_semana_anterior(tienda, panel):
    antes = {f["codigo_producto"]: f["coste"] for f in panel.pedido("2011-11-21")}
    cambian = panel.pedido(ULTIMA, "cambian")
    for f in cambian:
        assert f["diferencia"] == pytest.approx(f["coste"] - antes.get(f["codigo_producto"], 0), abs=0.011)
    assert cambian[0]["nombre"].startswith("RED WOOLLY HOTTIE") and cambian[0]["pedido"] == 0
    tamanos = [abs(f["diferencia"]) for f in cambian]
    assert tamanos == sorted(tamanos, reverse=True)


def test_balance_da_las_cifras_de_la_metodologia(panel):
    b = panel.balance()
    assert b["avisos"]["urgente"] == {"veces": 180, "faltaron": 136}
    assert sum(a["veces"] for a in b["avisos"].values()) == 11 * 981
    assert sum(a["faltaron"] for a in b["avisos"].values()) == b["faltas"] == 506
    assert len(b["semanas"]) == 11
    vendido, previsto = (sum(f[k] for f in b["semanas"]) for k in ("vendido", "previsto"))
    assert b["vendido_de_mas"] == round(100 * (vendido / previsto - 1)) == 35


def test_sirve_como_json(panel):
    json.dumps([panel.pedido(ULTIMA, f) for f in FILTROS], allow_nan=False)
