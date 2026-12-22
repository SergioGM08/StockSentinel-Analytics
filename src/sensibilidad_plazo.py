"""Qué cambia si el pedido tarda 4 semanas en llegar en vez de 1 (D-20).

Repite el mismo proceso: elige los parámetros antes de la prueba y los aplica en ella.
"""
import pedido as d
import prevision as p
import viabilidad as v
from calibrar_pedido import curvas, precio_referencia
from validar_modelos import SEMANAS_VALIDACION

PLAZO = 4
CUANTILES = [0.85, 0.90, 0.925, 0.95]


def main():
    antes, todo = p.cargar(hasta=v.INICIO_PRUEBA), p.cargar(hasta=v.FIN_PRUEBA)
    precio = precio_referencia(antes)
    validacion = list(antes.unidades.index[-SEMANAS_VALIDACION:])
    prueba = list(todo.unidades.index[todo.unidades.index >= v.INICIO_PRUEBA])
    ajuste = curvas(antes, validacion, precio, PLAZO, CUANTILES)
    examen = curvas(todo, prueba, precio, PLAZO, CUANTILES)
    for familia in ajuste:
        elegido = d.calibrar(ajuste[familia])
        r = examen[familia][elegido]
        print(
            f"{familia}: parámetro {elegido}  servicio {100 * r['servicio']:.1f} %  servidas "
            f"{100 * r['unidades_servidas']:.1f} %  stock {r['stock_medio']:,.0f} £  "
            f"coste {r['coste_total']:,.0f} £"
        )


if __name__ == "__main__":
    main()
