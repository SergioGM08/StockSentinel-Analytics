"""Compara cuántas semanas conviene promediar para anticipar las ventas de la siguiente (D-16).

Usa solo productos regulares y semanas de entrenamiento. Requiere haber ejecutado antes `dbt build`.
"""
import duckdb

import viabilidad as v

VENTANAS = [3, 4, 5, 6, 7, 8, 10, 12, 26]


def main():
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        ventas = con.sql(
            "select codigo_producto, semana, tramo, unidades from metricas_producto_semana "
            "join dim_producto using (codigo_producto) "
            "where es_regular and tramo in ('historia', 'entrenamiento')"
        ).df()
    entrenamiento = sorted(ventas[ventas.tramo == "entrenamiento"].semana.unique())
    unidades = ventas.pivot(index="semana", columns="codigo_producto", values="unidades")
    medias = {n: unidades.rolling(n).mean().shift(1).loc[entrenamiento] for n in VENTANAS}

    # Todas las ventanas se miden en los mismos casos: los que tienen historia para la más larga.
    reales = unidades.loc[entrenamiento].where(medias[max(VENTANAS)].notna())
    mitad = len(entrenamiento) // 2
    partes = {"todo": slice(None), "1.ª mitad": slice(mitad), "2.ª mitad": slice(mitad, None)}
    print(f"{int(reales.notna().sum().sum()):,} casos en {len(entrenamiento)} semanas")
    for n, media in medias.items():
        error = (reales - media).abs()
        texto = [
            f"{p}: {100 * error.iloc[s].sum().sum() / reales.iloc[s].sum().sum():.1f} %"
            for p, s in partes.items()
        ]
        print(f"{n:>2} semanas  " + "  ".join(texto))

    # Referencias para saber si el error de 6 semanas es alto.
    media = medias[6]
    ideal = (reales - reales.median()).abs().sum().sum() / reales.sum().sum()
    print(f"Mejor cifra fija por producto, conociendo ya las ventas: {100 * ideal:.1f} %")
    cuatro = unidades.rolling(4).sum().shift(-3).loc[entrenamiento].where(reales.notna())
    error = (cuatro - 4 * media).abs().sum().sum() / cuatro.sum().sum()
    print(f"Media de 6 semanas para el total de las 4 siguientes: {100 * error:.1f} %")
    tienda = reales.sum(axis=1)
    error = (tienda - media.where(reales.notna()).sum(axis=1)).abs().sum() / tienda.sum()
    print(f"Media de 6 semanas para la suma de los productos: {100 * error:.1f} %")


if __name__ == "__main__":
    main()
