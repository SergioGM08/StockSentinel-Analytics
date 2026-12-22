"""Ajusta el colchón de la regla simple y el cuantil del modelo antes de la prueba (D-22)."""
import pedido as d
import prevision as p
import viabilidad as v
from validar_modelos import SEMANAS_VALIDACION


def precio_referencia(ventas):
    """Precio medio de cada producto en las 13 últimas semanas conocidas."""
    return ventas.precio.iloc[-13:].mean()


def curvas(ventas, lunes, precio, plazo=d.PLAZO, cuantiles=d.CUANTILES):
    demanda = ventas.unidades.loc[lunes]
    familias = {
        "regla": d.niveles_regla(ventas, lunes, plazo),
        "modelo": d.niveles_modelo(ventas, lunes, cuantiles, plazo),
    }
    return {
        familia: {c: d.resumir(d.simular(demanda, s, plazo), precio) for c, s in niveles.items()}
        for familia, niveles in familias.items()
    }


def main():
    ventas = p.cargar(hasta=v.INICIO_PRUEBA)
    lunes = list(ventas.unidades.index[-SEMANAS_VALIDACION:])
    for familia, curva in curvas(ventas, lunes, precio_referencia(ventas)).items():
        elegido = d.calibrar(curva)
        print(f"\n{familia}: parámetro elegido {elegido}")
        for medida in ("servicio", "unidades_servidas"):
            stock = d.stock_a_igualdad(curva, medida, d.SERVICIO)
            print(f"  stock medio con {medida} al 95 % exacto: {stock:,.0f} £")
        for c in curva if familia == "modelo" else [0.0, 0.5, 1.0, 1.5, 2.0, elegido]:
            r = curva[c]
            print(
                f"  {c:<6} servicio {100 * r['servicio']:.1f} %  servidas "
                f"{100 * r['unidades_servidas']:.1f} %  stock {r['stock_medio']:,.0f} £  "
                f"coste {r['coste_total']:,.0f} £"
            )


if __name__ == "__main__":
    main()
