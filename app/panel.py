"""Lo que la web enseña además de las consultas: ventas anteriores, qué revisar primero y si acierta.

Está aparte de consultas.py porque el asistente no lo usa. `ventas` y `pedido` solo usan lo que se
sabía el lunes elegido. `balance` es distinto a propósito: compara lo previsto con lo que pasó después.
"""
import pandas as pd

from consultas import RESULTADOS, filas

SEMANAS_GRAFICO = 12
GASTO = 0.8  # parte del coste que suman los de «Mayor gasto»
CAMBIOS = 50  # productos en «Los que más cambian»


class Panel:
    def __init__(self, tienda, pedidos, historial):
        self.tienda = tienda
        self.historial = historial.pivot(
            index="semana", columns="codigo_producto", values="unidades"
        ).sort_index()
        reales = pedidos[["semana", "codigo_producto", "ventas_reales", "perdidas_modelo"]]
        self.resultado = tienda.tabla.merge(
            reales, on=["semana", "codigo_producto"], validate="one_to_one"
        )

    @classmethod
    def cargar(cls, tienda, carpeta=RESULTADOS):
        leer = lambda nombre: pd.read_parquet(carpeta / f"{nombre}.parquet")  # noqa: E731
        return cls(tienda, leer("pedidos_prueba"), leer("historial_ventas"))

    # La web no enseña la primera semana: empieza con el almacén lleno y no pide nada.
    @property
    def semanas(self):
        return self.tienda.semanas[1:]

    def ventas(self, codigo, semana):
        """Ventas de las 12 semanas anteriores a ese lunes y lo previsto para la que empieza."""
        lunes = pd.Timestamp(semana)
        antes = self.historial.loc[self.historial.index < lunes, codigo].tail(SEMANAS_GRAFICO)
        f = self.tienda._producto(codigo, lunes)
        return {
            "anteriores": [(s, int(u)) for s, u in antes.items()],
            "prevision": round(f.p50_1s),
            "venta_alta": round(f.p80_1s),
        }

    def pedido(self, semana, ver="todo"):
        """Tabla del pedido, con lo que se pidió el lunes anterior. `ver` elige qué revisar.

        "todo"; "aviso" (urgentes y en riesgo); "gasto" (los que suman el 80 % del coste);
        "cambian" (los 50 cuyo coste más cambia, también los que ya no se piden).
        """
        lunes = pd.Timestamp(semana)
        t = self.tienda._tabla(lunes)
        anterior = self._anterior(lunes)
        if anterior is None:
            t = t.assign(pedido_anterior=None, diferencia=None)
        else:
            antes = anterior.set_index("codigo_producto")
            t = t.assign(
                pedido_anterior=t.codigo_producto.map(antes.pedido).astype(int),
                diferencia=(t.coste - t.codigo_producto.map(antes.coste)).round(2),
            )
        t = t.sort_values(["coste", "codigo_producto"], ascending=[False, True])
        con_pedido = t[t.pedido > 0]
        if ver == "aviso":
            t = con_pedido[con_pedido.aviso != "ninguno"]
        elif ver == "gasto":
            acumulado = con_pedido.coste.cumsum() - con_pedido.coste
            t = con_pedido[acumulado < GASTO * con_pedido.coste.sum()]
        elif ver == "cambian":
            t = t.assign(cambio=t.diferencia.astype(float).abs())
            t = t[t.cambio > 0].sort_values(["cambio", "codigo_producto"], ascending=[False, True])
            t = t.head(CAMBIOS)
        elif ver == "todo":
            t = con_pedido
        else:
            raise ValueError(f"No existe el filtro «{ver}»")
        columnas = ["codigo_producto", "nombre", "pedido", "stock", "coste"]
        columnas += ["pedido_anterior", "diferencia", "aviso"]
        return filas(t, columnas)

    def _anterior(self, lunes):
        """Tabla del lunes anterior, o nada si es el primero que enseña la web."""
        i = self.tienda.semanas.index(lunes)
        return self.tienda._tabla(self.tienda.semanas[i - 1]) if i > 1 else None

    def cambios(self, semana):
        """Diferencia de los totales con el lunes anterior, y qué productos entran y salen."""
        lunes = pd.Timestamp(semana)
        anterior = self._anterior(lunes)
        if anterior is None:
            return None
        t = self.tienda._tabla(lunes)
        ahora, antes = set(t[t.pedido > 0].codigo_producto), set(
            anterior[anterior.pedido > 0].codigo_producto
        )
        return {
            "coste": round(float(t.coste.sum() - anterior.coste.sum()), 2),
            "unidades": int(t.pedido.sum() - anterior.pedido.sum()),
            "productos": len(ahora) - len(antes),
            "urgentes": int((t.aviso == "urgente").sum() - (anterior.aviso == "urgente").sum()),
            "entran": len(ahora - antes),
            "salen": len(antes - ahora),
        }

    def balance(self):
        """Lo previsto frente a lo que pasó en las semanas que enseña la web. Usa ventas posteriores."""
        t = self.resultado[self.resultado.semana.isin(self.semanas)]
        falto = t.perdidas_modelo > 0
        avisos = {
            aviso: {"veces": int((t.aviso == aviso).sum()), "faltaron": int(falto[t.aviso == aviso].sum())}
            for aviso in ("urgente", "en riesgo", "ninguno")
        }
        semanal = t.groupby("semana")[["p50_1s", "ventas_reales"]].sum()
        return {
            "avisos": avisos,
            "faltas": int(falto.sum()),
            "semanas": [
                {"semana": s, "previsto": round(f.p50_1s), "vendido": int(f.ventas_reales)}
                for s, f in semanal.iterrows()
            ],
            "vendido_de_mas": round(100 * (t.ventas_reales.sum() / t.p50_1s.sum() - 1)),
        }
