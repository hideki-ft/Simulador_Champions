"""Δ pareado del modo en vivo en la prueba (Mundial 2022 + Euro 2024, StatsBomb Open Data):
configuración publicada ahora (prior Dixon-Coles internacional, Poisson puro tras la regla de
activación) contra la publicada antes (prior constante λ0 = 1.309, β0 = 2.5, sin tabla de
marcador, con xG y rojas). MODELO §6 y §8; resultado en docs/experimentos.md (Fase 6, prior DC).

    RPS por partido = media del RPS sobre los t elegidos; Δ = RPS(DC) − RPS(constante), IC95
    bootstrap por partido (evaluacion.metricas.bootstrap_diferencia, semilla fija).

Uso (desde la raíz, con el entorno de pipeline/):
    python scripts/delta_envivo.py
Requiere data/interim (statsbomb_*.parquet y prior_envivo.parquet, ver docs/experimentos.md).
"""

import pandas as pd

from simchamp.evaluacion import metricas
from simchamp.evaluacion import repeticion_envivo as R
from simchamp.modelos import en_vivo, xg_sintetico


def main() -> None:
    partidos, minutos, tramos = R.cargar()
    est = R.estados(partidos, minutos)
    prueba = est[est["torneo"].isin(R.PRUEBA)]
    coef = xg_sintetico.ajustar(xg_sintetico.regular(tramos, R.ENTRENAMIENTO)).coef

    lam0 = R.prior_constante(partidos)
    lam_c = pd.DataFrame({"match_id": partidos["match_id"], "lambda_l": lam0, "lambda_v": lam0})
    ll, lv = R.prior_desde_tabla(R.INTERIM / "prior_envivo.parquet", partidos)
    lam_dc = pd.DataFrame({"match_id": partidos["match_id"], "lambda_l": ll, "lambda_v": lv})

    antes = {**en_vivo.PARAMS_DEFECTO, "beta0": 2.5, "multMarcador": R.escalar_marcador(0.0)}
    ahora = {**en_vivo.PARAMS_DEFECTO, "beta0": 4.0, "usarXg": False, "rojaPropia": 1.0, "rojaRival": 1.0,
             "multMarcador": R.escalar_marcador(0.0)}
    p_antes = R.predecir(prueba, lam_c, antes, "sintetico", coef)
    p_ahora = R.predecir(prueba, lam_dc, ahora, "sintetico", coef)
    for nombre, ts in (("t = 0", (0,)), ("t = 60", (60,)), ("medio t = 15…90", R.TIEMPOS_CALIBRACION)):
        a, b = R.rps_por_partido(p_ahora, ts), R.rps_por_partido(p_antes, ts)
        d, lo, hi = metricas.bootstrap_diferencia(a.to_numpy(), b.loc[a.index].to_numpy())
        print(f"{nombre:16s} ahora {a.mean():.4f} · antes {b.mean():.4f} · Δ {d:+.4f} [{lo:+.4f}, {hi:+.4f}]")


if __name__ == "__main__":
    main()
