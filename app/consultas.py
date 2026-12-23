"""Las seis consultas del asistente. Todas las cifras que diga saldrán de aquí.

Solo leen los archivos de resultados/: no entrenan nada ni necesitan la base de datos. Cada consulta
devuelve un diccionario con `datos` (las cifras), `tabla` (lo que se enseña debajo de la respuesta)
y `avisos` (lo que hay que decir siempre). El stock, el plazo y los costes son SUPUESTOS.

Cada consulta usa solo lo que se sabía el lunes de la semana elegida, nunca las ventas de después.
La excepción es la comparación con la regla simple, que resume las 12 semanas ya terminadas.
"""
import difflib
import json
import math
import re
from pathlib import Path

import pandas as pd

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"

# Un producto lleva aviso si su stock no llega a estas ventas de una semana, que es lo que tarda en
# llegar el pedido (D-30). Cada producto recibe solo el aviso más grave.
URGENTE, EN_RIESGO = "p50_1s", "p80_1s"
SIGNIFICADO = {
    "urgente": "Lo más probable es que se agoten antes de que llegue el pedido.",
    "en riesgo": "Podrían agotarse si se vende más de lo normal.",
}
# Parte de los casos en que las ventas de dos semanas no superan cada columna.
COBERTURA = {"p50_2s": 50, "p65_2s": 65, "p80_2s": 80, "p90_2s": 90, "p95_2s": 95}

SIMULADO = (
    "Simulación: las ventas son reales, de 2011. El stock, el plazo de entrega (1 semana) y el "
    "coste de compra (50 % del precio) son supuestos."
)
VARIACION = (
    "La cantidad de cada producto es orientativa: si se repite el cálculo, puede cambiar bastante. "
    "Los totales son estables."
)
MEDIANA = (
    "La previsión es la cifra central: la mitad de las veces se vende más. En conjunto se queda "
    "corta, así que no sirve como cantidad que pedir."
)
SIN_PEDIDO = (
    "Es la primera semana de la simulación, que empieza con el almacén lleno: no se pide nada."
)
NO_ES_AHORRO = (
    "Tener menos stock libera dinero, pero no es un ahorro: el coste total es casi igual, porque "
    "cuando el modelo falla deja sin servir más unidades."
)


class ErrorConsulta(ValueError):
    """La consulta no se puede responder. El mensaje está escrito para quien pregunta."""


def filas(tabla, columnas):
    """Filas con tipos básicos de Python, listas para guardar como JSON."""
    return json.loads(tabla[columnas].to_json(orient="records", double_precision=2))


def palabras(texto):
    """Palabras en minúscula y sin plural, para que «lunch bags» encuentre LUNCH BAG."""
    return [p[:-1] if len(p) > 3 and p.endswith("s") else p for p in re.findall(r"\w+", texto.lower())]


class Tienda:
    def __init__(self, pedidos, previsiones, fiabilidad, examen):
        fiabilidad = fiabilidad.assign(error=100 * fiabilidad.desvio / fiabilidad.vendido)
        # Tres grupos iguales, del que menos falló al que más (D-31).
        fiabilidad["fiabilidad"] = pd.qcut(
            fiabilidad.error.rank(method="first"), 3, labels=["alta", "media", "baja"]
        ).astype(str)
        # Lo que solo se sabe al terminar la semana no entra en las consultas.
        conocido = pedidos.drop(columns=["ventas_reales", "perdidas_modelo", "perdidas_regla"])
        t = conocido.merge(previsiones, on=["semana", "codigo_producto"], validate="one_to_one")
        t = t.merge(
            fiabilidad[["codigo_producto", "error", "fiabilidad"]],
            on="codigo_producto",
            validate="many_to_one",
        )
        if len(t) != len(pedidos):
            raise ValueError("Los archivos de resultados/ no tienen los mismos productos y semanas")
        t = t.rename(columns={"disponible_modelo": "stock", "pedido_modelo": "pedido"})
        t["coste"] = t.pedido * t.coste_unitario
        t["valor_stock"] = t.stock * t.coste_unitario
        t["exceso"] = (t.stock - t.objetivo_modelo).clip(lower=0)
        t["valor_exceso"] = t.exceso * t.coste_unitario
        t["aviso"] = "ninguno"
        t.loc[t.stock < t[EN_RIESGO], "aviso"] = "en riesgo"
        t.loc[t.stock < t[URGENTE], "aviso"] = "urgente"
        self.tabla = t
        self.examen = examen
        self.semanas = sorted(t.semana.unique())
        self.nombres = t.drop_duplicates("codigo_producto").set_index("codigo_producto").nombre

    @classmethod
    def cargar(cls, carpeta=RESULTADOS):
        leer = lambda nombre: pd.read_parquet(carpeta / f"{nombre}.parquet")  # noqa: E731
        examen = json.loads((carpeta / "examen_final.json").read_text(encoding="utf-8"))
        return cls(
            leer("pedidos_prueba"), leer("previsiones_prueba"), leer("fiabilidad_producto"), examen
        )

    # --- Piezas comunes -------------------------------------------------------------------------

    def _semana(self, semana):
        """Lunes de la semana pedida. Sin semana, la última disponible."""
        if semana is None:
            return self.semanas[-1]
        try:
            dia = pd.Timestamp(semana).normalize()
        except (ValueError, TypeError):
            dia = pd.NaT
        if pd.isna(dia):
            raise ErrorConsulta(f"No entiendo la fecha «{semana}». Escríbela como 2011-10-24.")
        lunes = dia - pd.Timedelta(days=dia.weekday())
        if lunes not in self.semanas:
            raise ErrorConsulta(
                f"No hay datos de esa semana. Van del lunes {self.semanas[0]:%Y-%m-%d} "
                f"al lunes {self.semanas[-1]:%Y-%m-%d}."
            )
        return lunes

    def _tabla(self, lunes):
        return self.tabla[self.tabla.semana == lunes]

    def _producto(self, codigo, lunes):
        codigo = str(codigo).strip().upper()
        if codigo not in self.nombres.index:
            raise ErrorConsulta(
                f"El código «{codigo}» no está entre los {len(self.nombres)} productos con venta "
                "regular. Búscalo antes por su nombre."
            )
        t = self._tabla(lunes)
        return t[t.codigo_producto == codigo].iloc[0]

    def _respuesta(self, lunes, datos, tabla, avisos=()):
        if lunes == self.semanas[0]:
            avisos = [SIN_PEDIDO, *avisos]
        return {
            "semana": f"{lunes:%Y-%m-%d}",
            "datos": datos,
            "tabla": tabla,
            "avisos": [SIMULADO, *avisos],
        }

    @staticmethod
    def _limite(limite):
        if limite is not None and (isinstance(limite, bool) or not isinstance(limite, int) or limite < 1):
            raise ErrorConsulta("El límite de filas tiene que ser un número entero desde 1.")
        return limite

    # --- Las seis consultas ---------------------------------------------------------------------

    def buscar_producto(self, texto, limite=10):
        """Productos cuyo nombre contiene todas las palabras, o el que tiene ese código."""
        limite = self._limite(limite)
        codigo = str(texto).strip().upper()
        buscadas = palabras(str(texto))
        if not buscadas:
            raise ErrorConsulta("Escribe el nombre o el código de un producto.")
        parecidos = False
        if codigo in self.nombres.index:
            encontrados = [codigo]
        else:
            claves = {c: palabras(n) for c, n in self.nombres.items()}
            encontrados = [
                c
                for c, clave in claves.items()
                if all(any(p.startswith(b) for p in clave) for b in buscadas)
            ]
            if not encontrados:
                # Ninguno contiene todas las palabras: se prueba con erratas.
                parecidos = True
                vocabulario = sorted({p for clave in claves.values() for p in clave})
                cercanas = [set(difflib.get_close_matches(b, vocabulario, 5, 0.8)) for b in buscadas]
                encontrados = [
                    c for c, clave in claves.items() if all(x & set(clave) for x in cercanas)
                ]
        t = self._tabla(self.semanas[-1])
        t = t[t.codigo_producto.isin(encontrados)].sort_values(
            ["media_6", "codigo_producto"], ascending=[False, True]
        )
        return {
            "datos": {
                "encontrados": len(t),
                "mostrados": len(t.head(limite)) if limite else len(t),
                "son_aproximados": parecidos and len(t) > 0,
            },
            "tabla": filas(t.head(limite) if limite else t, ["codigo_producto", "nombre", "precio"]),
            "avisos": []
            if len(t)
            else [
                f"Solo están los {len(self.nombres)} productos con venta regular, con el nombre en "
                "inglés."
            ],
        }

    def ver_pedido(self, semana=None, limite=20):
        """Pedido de la semana, lo que cuesta y los productos que se pueden agotar antes de que llegue."""
        limite = self._limite(limite)
        lunes = self._semana(semana)
        t = self._tabla(lunes)
        pedido = t[t.pedido > 0].sort_values(["coste", "codigo_producto"], ascending=[False, True])
        urgentes = self._avisados(t, "urgente", URGENTE)
        en_riesgo = self._avisados(t, "en riesgo", EN_RIESGO)
        columnas = ["codigo_producto", "nombre", "stock", "pedido", "coste"]
        return self._respuesta(
            lunes,
            {
                "productos": len(pedido),
                "unidades": int(pedido.pedido.sum()),
                "coste": round(float(pedido.coste.sum()), 2),
                "llega": f"{lunes + pd.Timedelta(weeks=1):%Y-%m-%d}",
                "productos_mostrados": len(pedido.head(limite)) if limite else len(pedido),
                "productos_urgentes": len(urgentes),
                "productos_en_riesgo": len(en_riesgo),
                "significado": SIGNIFICADO,
                "urgentes": urgentes,
                "en_riesgo": en_riesgo,
            },
            filas(pedido.head(limite) if limite else pedido, columnas),
            [VARIACION],
        )

    @staticmethod
    def _avisados(t, aviso, ventas):
        """Productos con ese aviso, primero donde más margen se perdería con esas ventas."""
        t = t[t.aviso == aviso]
        t = t.assign(
            margen=(t[ventas] - t.stock) * (t.precio - t.coste_unitario),
            prevision_1_semana=t.p50_1s.round().astype(int),
            venta_alta_1_semana=t.p80_1s.round().astype(int),
        ).sort_values(["margen", "codigo_producto"], ascending=[False, True])
        columnas = ["prevision_1_semana", "venta_alta_1_semana", "pedido", "aviso"]
        return filas(t, ["codigo_producto", "nombre", "stock", *columnas])

    def explicar_pedido(self, codigo, semana=None):
        """De dónde sale la cantidad: ventas previstas, colchón, nivel que se busca y stock."""
        lunes = self._semana(semana)
        f = self._producto(codigo, lunes)
        prevision = round(f.p50_2s)
        nivel, stock, pedido = int(f.objetivo_modelo), int(f.stock), int(f.pedido)
        if pedido:
            motivo = (
                f"Para cubrir dos semanas hacen falta {nivel} unidades: {prevision} que se espera "
                f"vender y {nivel - prevision} de colchón. Hay {stock}, así que se piden {pedido}."
            )
        else:
            motivo = (
                f"Para cubrir dos semanas hacen falta {nivel} unidades y ya hay {stock}, así que "
                "no se pide."
            )
        datos = {
            "codigo_producto": f.codigo_producto,
            "nombre": f.nombre,
            "venta_media_6_semanas": round(float(f.media_6), 1),
            "prevision_2_semanas": prevision,
            "colchon": nivel - prevision,
            "nivel_objetivo": nivel,
            "stock": stock,
            "pedido": pedido,
            "coste_unitario": round(float(f.coste_unitario), 2),
            "coste": round(float(f.coste), 2),
            "aviso": f.aviso,
            "desvio_por_cada_100": round(float(f.error)),
            "fiabilidad": f.fiabilidad,
            "motivo": motivo,
        }
        tabla = [
            {"metodo": "modelo", "nivel_objetivo": nivel, "stock": stock, "pedido": pedido},
            {
                "metodo": "regla simple",
                "nivel_objetivo": int(f.objetivo_regla),
                "stock": int(f.disponible_regla),
                "pedido": int(f.pedido_regla),
            },
        ]
        return self._respuesta(lunes, datos, tabla, [VARIACION])

    def simular_cantidad(self, codigo=None, cantidad=None, proporcion=None, semana=None):
        """Qué pasa si se pide otra cantidad, o una proporción (0.5 = la mitad) de la recomendada.

        Sin código, aplica la proporción a todo el pedido.
        """
        lunes = self._semana(semana)
        if (cantidad is None) == (proporcion is None):
            raise ErrorConsulta("Indica una cantidad o una proporción del pedido, no las dos.")
        valor = proporcion if cantidad is None else cantidad
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not 0 <= valor < math.inf:
            raise ErrorConsulta("La cantidad tiene que ser un número desde 0.")
        if cantidad is not None and cantidad != int(cantidad):
            raise ErrorConsulta("La cantidad tiene que ser un número entero de unidades.")
        if codigo is None:
            if cantidad is not None:
                raise ErrorConsulta("Para una cantidad concreta hace falta indicar el producto.")
            return self._simular_todo(lunes, proporcion)

        f = self._producto(codigo, lunes)
        recomendada = int(f.pedido)
        nueva = int(cantidad) if cantidad is not None else math.ceil(round(recomendada * proporcion, 6))
        semanal = f.p50_2s / 2

        def situacion(unidades):
            total = int(f.stock) + unidades
            return {
                "pedido": unidades,
                "coste": round(unidades * float(f.coste_unitario), 2),
                "stock_mas_pedido": total,
                "semanas_que_dura": round(total / semanal, 1) if semanal >= 0.5 else None,
                "probabilidad_de_que_baste": self._cobertura(f, total),
            }

        datos = {
            "codigo_producto": f.codigo_producto,
            "nombre": f.nombre,
            "prevision_2_semanas": round(f.p50_2s),
            "recomendado": situacion(recomendada),
            "simulado": situacion(nueva),
            "diferencia_de_coste": round((nueva - recomendada) * float(f.coste_unitario), 2),
            "aviso": f.aviso,
        }
        tabla = [{"opcion": o, **datos[o]} for o in ("recomendado", "simulado")]
        return self._respuesta(lunes, datos, tabla, [VARIACION])

    @staticmethod
    def _cobertura(fila, total):
        """Entre qué dos porcentajes queda la probabilidad de que `total` cubra dos semanas."""
        superados = [n for c, n in COBERTURA.items() if total >= fila[c]]
        niveles = list(COBERTURA.values())
        if not superados:
            return f"menos del {niveles[0]} %"
        if superados[-1] == niveles[-1]:
            return f"{niveles[-1]} % o más"
        return f"entre el {superados[-1]} % y el {niveles[len(superados)]} %"

    def _simular_todo(self, lunes, proporcion):
        t = self._tabla(lunes)
        t = t[t.pedido > 0]
        nuevo = (t.pedido * proporcion).round(6).map(math.ceil)

        def situacion(pedido):
            total = t.stock + pedido
            return {
                "unidades": int(pedido.sum()),
                "coste": round(float((pedido * t.coste_unitario).sum()), 2),
                "productos_con_95_o_mas": int((total >= t.p95_2s).sum()),
                "productos_con_menos_de_80": int((total < t.p80_2s).sum()),
                "productos_con_menos_de_50": int((total < t.p50_2s).sum()),
            }

        datos = {
            "productos": len(t),
            "proporcion": proporcion,
            "recomendado": situacion(t.pedido),
            "simulado": situacion(nuevo),
        }
        datos["diferencia_de_coste"] = round(
            datos["simulado"]["coste"] - datos["recomendado"]["coste"], 2
        )
        tabla = [{"opcion": o, **datos[o]} for o in ("recomendado", "simulado")]
        aviso = "Los porcentajes son la probabilidad de que el stock y el pedido basten dos semanas."
        return self._respuesta(lunes, datos, tabla, [aviso])

    def ver_prevision(self, codigo=None, semana=None, orden="ventas", limite=10):
        """Ventas previstas y fiabilidad de un producto, o la lista de los que más destacan.

        orden: "ventas" (los que más se venderán) o "menos_fiables", solo entre lo que se pide esa
        semana: los que ya casi no se venden fallan mucho en proporción, pero no se decide nada con ellos.
        """
        limite = self._limite(limite)
        lunes = self._semana(semana)
        ordenes = {"ventas": "p50_2s", "menos_fiables": "error"}
        if orden not in ordenes:
            raise ErrorConsulta(f"El orden tiene que ser uno de estos: {', '.join(ordenes)}.")
        if codigo is None:
            t = self._tabla(lunes)
            if orden == "menos_fiables":
                t = t[t.pedido > 0]
            t = t.sort_values(
                [ordenes[orden], "codigo_producto"], ascending=[False, True]
            )
            t = t.head(limite) if limite else t
        else:
            t = self._producto(codigo, lunes).to_frame().T
        t = t.assign(
            venta_media_6_semanas=t.media_6.astype(float).round(1),
            prevision_1_semana=t.p50_1s.astype(float).round().astype(int),
            prevision_2_semanas=t.p50_2s.astype(float).round().astype(int),
            maximo_probable_2_semanas=t.objetivo_modelo.astype(int),
            desvio_por_cada_100=t.error.astype(float).round().astype(int),
        )
        tabla = filas(
            t,
            [
                "codigo_producto",
                "nombre",
                "venta_media_6_semanas",
                "prevision_1_semana",
                "prevision_2_semanas",
                "maximo_probable_2_semanas",
                "pedido",
                "desvio_por_cada_100",
                "fiabilidad",
            ],
        )
        datos = {"orden": orden, "productos": len(tabla)} if codigo is None else tabla[0]
        fiabilidad = (
            "La fiabilidad compara productos entre sí: cuántas unidades se desvió la previsión por "
            "cada 100 vendidas entre marzo y septiembre de 2011. Baja es el tercio que más falló."
        )
        return self._respuesta(lunes, datos, tabla, [MEDIANA, fiabilidad])

    def resumen_tienda(self, semana=None, limite=10):
        """Dinero en el almacén, lo que sobra y la comparación con pedir con la regla simple."""
        limite = self._limite(limite)
        lunes = self._semana(semana)
        t = self._tabla(lunes)
        sobra = t[t.exceso > 0].sort_values(["valor_exceso", "codigo_producto"], ascending=[False, True])
        politica = {
            nombre: {
                "stock_medio": round(r["stock_medio"]),
                "semanas_sin_faltas": round(100 * r["servicio"], 1),
                "unidades_servidas": round(100 * r["unidades_servidas"], 1),
                "coste_total": round(r["coste_total"]),
            }
            for nombre, r in self.examen["pedido_simulado"].items()
        }
        modelo, regla = politica["modelo"], politica["regla"]
        datos = {
            "valor_stock": round(float(t.valor_stock.sum()), 2),
            "valor_exceso": round(float(t.valor_exceso.sum()), 2),
            "productos_con_exceso": len(sobra),
            "comparacion_12_semanas": {
                "desde": f"{self.semanas[0]:%Y-%m-%d}",
                "hasta": f"{self.semanas[-1] + pd.Timedelta(days=6):%Y-%m-%d}",
                **politica,
                "stock_liberado": regla["stock_medio"] - modelo["stock_medio"],
                "stock_liberado_porcentaje": round(
                    100 * (1 - modelo["stock_medio"] / regla["stock_medio"])
                ),
                "diferencia_de_coste_total": modelo["coste_total"] - regla["coste_total"],
            },
        }
        tabla = filas(
            (sobra.head(limite) if limite else sobra).assign(
                prevision_2_semanas=lambda x: x.p50_2s.round().astype(int)
            ),
            [
                "codigo_producto",
                "nombre",
                "stock",
                "prevision_2_semanas",
                "objetivo_modelo",
                "exceso",
                "valor_exceso",
            ],
        )
        momento = (
            "El valor del stock es el del lunes, a precio de coste. El stock medio de la comparación "
            "es más bajo porque cuenta lo que se vende durante la semana."
        )
        return self._respuesta(lunes, datos, tabla, [momento, NO_ES_AHORRO])
