"""Elige el modelo de previsión sin mirar el periodo de prueba (D-18).

Prevé las 26 últimas semanas de entrenamiento, del 14-3-2011 al 5-9-2011, y vuelve a entrenar cada 4.
Compara el modelo con reglas sencillas para el plazo de una semana y el de dos.
"""
import prevision as p
import viabilidad as v

SEMANAS_VALIDACION = 26
ANIO_ANTERIOR = ["anio_anterior", "subida_producto", "subida_tienda"]


def comparar(ventas, horizonte):
    lunes = list(ventas.unidades.index[-SEMANAS_VALIDACION:])
    lunes = lunes[: len(lunes) - horizonte + 1]
    real = p.ventas_siguientes(ventas.unidades, horizonte).loc[lunes]
    media = p.media_previa(ventas.unidades, p.SEMANAS_MEDIA).loc[lunes] * horizonte
    subida, subida_tienda = p.subida_anterior(ventas.unidades, horizonte)
    subida = subida.fillna(1)  # sin datos del año anterior, la media se queda como está
    columnas = p.variables(ventas, horizonte)[0].columns
    previsiones = {
        "Media de 6 semanas": media,
        "Media de 6 × 0,8": media * 0.8,
        "Media de 6 × subida de la tienda hace un año": media.mul(subida_tienda.loc[lunes], axis=0),
        "Media de 6 × raíz de la subida del producto": media * subida.loc[lunes] ** 0.5,
        "LightGBM": p.prever(ventas, horizonte, lunes),
        "LightGBM sin el año anterior": p.prever(
            ventas, horizonte, lunes, columnas=[c for c in columnas if c not in ANIO_ANTERIOR]
        ),
        "LightGBM con el doble de árboles y de hojas": p.prever(
            ventas, horizonte, lunes, n_estimators=600, num_leaves=31
        ),
    }
    print(f"\nPlazo de {horizonte} semana(s): {real.size:,} casos, {len(lunes)} lunes")
    for nombre, prevision in previsiones.items():
        sesgo = prevision.sum().sum() / real.sum().sum() - 1
        print(f"{nombre:<46} error {100 * p.wape(real, prevision):.1f} %  sesgo {100 * sesgo:+.1f} %")


def main():
    ventas = p.cargar(hasta=v.INICIO_PRUEBA)
    for horizonte in (1, 2):
        comparar(ventas, horizonte)


if __name__ == "__main__":
    main()
