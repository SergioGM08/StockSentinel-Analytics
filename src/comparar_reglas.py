"""Compara la media de 6 semanas con reglas que parten de las ventas del año anterior.

Usa solo productos regulares y semanas de entrenamiento con datos del año anterior. Requiere haber
ejecutado antes `dbt build`.
"""
import duckdb
import pandas as pd

import viabilidad as v

SEMANAS_MEDIA = 6
LIMITE = 2  # la dinámica reciente puede, como mucho, doblar o dividir entre dos


def main():
    ruta = v.RAIZ / "data" / "stocksentinel.duckdb"
    with duckdb.connect(str(ruta), read_only=True) as con:
        ventas = con.sql(
            "select codigo_producto, semana, unidades from metricas_producto_semana "
            "join dim_producto using (codigo_producto) "
            "where es_regular and tramo in ('historia', 'entrenamiento')"
        ).df()
    abiertas = ventas.pivot(index="semana", columns="codigo_producto", values="unidades")
    semanas = pd.date_range(abiertas.index.min(), abiertas.index.max(), freq="7D")
    unidades = abiertas.reindex(semanas)

    reciente = abiertas.rolling(SEMANAS_MEDIA).mean().shift(1).reindex(semanas)
    reciente_anterior = reciente.shift(52)
    misma_semana = unidades.shift(52)
    # Media de cinco semanas alrededor de la misma semana del año anterior, para quitar ruido.
    cinco_semanas = unidades.rolling(5, center=True, min_periods=1).mean().shift(52)
    dinamica = (reciente / reciente_anterior.where(reciente_anterior > 0)).fillna(1)
    dinamica = dinamica.clip(1 / LIMITE, LIMITE)

    reglas = {
        "Media de las 6 últimas semanas": reciente,
        "Misma semana del año anterior": misma_semana,
        "Misma semana × dinámica de 6 semanas": misma_semana * dinamica,
        "5 semanas del año anterior × dinámica": cinco_semanas * dinamica,
        "Mitad media de 6, mitad la regla anterior": (reciente + cinco_semanas * dinamica) / 2,
    }
    validas = unidades.notna() & reciente.notna() & reciente_anterior.notna() & misma_semana.notna()
    reales = unidades.where(validas)[semanas >= "2010-11-29"].dropna(how="all")
    casos = int(reales.notna().sum().sum())
    print(f"{casos:,} casos en {len(reales)} semanas, desde el {reales.index.min().date()}")
    for nombre, prevision in reglas.items():
        error = (reales - prevision.loc[reales.index]).abs().sum().sum() / reales.sum().sum()
        print(f"{nombre:<42} {100 * error:.1f} %")


if __name__ == "__main__":
    main()
