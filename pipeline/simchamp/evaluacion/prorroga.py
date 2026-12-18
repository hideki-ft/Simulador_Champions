"""κ de la prórroga (MODELO §7.4): λ_ET = κ · λ_90 / 3, estimado sin tocar el holdout.

Idea simple: la prórroga dura 30', un tercio de un partido. Si se jugara al mismo ritmo de gol que
los 90', los goles esperados serían (λ_L + λ_V)/3. κ mide cuánto más lento (κ < 1) o más rápido
(κ > 1) se juega la prórroga. El motor usa κ = 0.90 (valor inicial de MODELO §7.4, "[calibrar]").

Estimador (κ es un escalar; los λ se fijan, salen del modelo pre-partido congelado antes del día
del partido): los goles de la prórroga del partido m son X_m ~ Poisson(κ · b_m), con
b_m = (λ_L,m + λ_V,m)/3. La log-verosimilitud ℓ(κ) = Σ_m [X_m · log(κ b_m) − κ b_m] + cte tiene
derivada Σ X_m / κ − Σ b_m, que se anula en
    κ̂ = Σ X_m / Σ b_m.
IC 95 % exacto (Garwood) para un total de Poisson X = Σ X_m con exposición B = Σ b_m:
    [χ²(0.025; 2X) / 2,  χ²(0.975; 2X + 2) / 2] / B.

Partidos usados (regla 2 de CLAUDE.md: nada del holdout):
  - clubes: UCL y UEL con prórroga de 2011-12 a 2020-21 (antes de las temporadas del holdout,
    2021-22 → 2025-26). openfootball escribe "a.e.t." con el marcador a 90' y a 120', así que entran
    también las prórrogas sin goles. λ del modelo final (`dixon_coles__neutral=True`) ajustado con
    los partidos de fecha < la del partido.
  - selecciones: fases finales continentales 2014 → 2025 (el tuning de la Fase 3b). λ de las
    predicciones guardadas del modelo final (`dc_int__neutral=True__rho=True`), congeladas el día
    del partido. Los Mundiales (validación) no se usan. OJO: martj42 no marca la prórroga; la
    ingesta la detecta por goles con minuto > 90, así que las prórrogas SIN goles no aparecen
    (selección por el resultado) y κ̂ sale sesgado hacia arriba. Se imprime solo como control.

Uso (desde pipeline/):  python -m simchamp.evaluacion.prorroga
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.stats import chi2

from simchamp.evaluacion.walk_forward import INTERIM, SPLITS, contexto_por_defecto

KAPPA_MOTOR = 0.90  # valor que usa el motor (params_*.json → prorroga_kappa)


def kappa_mle(goles_et, base) -> dict:
    """κ̂ = Σ X / Σ b con IC 95 % de Garwood (MODELO §7.4; fórmulas en el docstring del módulo).

    goles_et: vector X_m de goles en la prórroga; base: vector b_m = (λ_L + λ_V)/3.
    """
    x = np.asarray(goles_et, dtype=float)
    b = np.asarray(base, dtype=float)
    if x.shape != b.shape or len(x) == 0 or np.any(b <= 0) or np.any(x < 0):
        raise ValueError("kappa_mle: vectores de igual largo, b > 0 y X ≥ 0")
    X, B = float(x.sum()), float(b.sum())
    lo = chi2.ppf(0.025, 2 * X) / 2 if X > 0 else 0.0
    hi = chi2.ppf(0.975, 2 * X + 2) / 2
    return dict(n=len(x), goles=int(round(X)), base=B, kappa=X / B, ic=(lo / B, hi / B))


def casos_clubes(partidos: pd.DataFrame | None = None) -> pd.DataFrame:
    """UCL/UEL con prórroga antes del holdout; λ del modelo final con datos de fecha < la del partido."""
    from simchamp.exportar.params import FINAL, ajustar_final
    from simchamp.modelos import dixon_coles as DC

    partidos = partidos if partidos is not None else pd.read_parquet(INTERIM / "partidos.parquet")
    inicio_holdout = pd.Timestamp(f"{SPLITS['holdout'][0][:4]}-07-01")
    et = partidos[partidos["competicion"].isin(["UCL", "UEL", "UECL"]) & partidos["gl120"].notna()
                  & (partidos["fecha"] < inicio_holdout)
                  & ~partidos["temporada"].isin(SPLITS["holdout"])].copy()
    ctx = contexto_por_defecto()
    filas = []
    for _, m in et.sort_values("fecha").iterrows():
        p, elo, _, _ = ajustar_final(m["fecha"].strftime("%Y-%m-%d"), FINAL["params"], partidos, ctx)
        ll, lv = DC.lambdas(p, [m["local_id"]], [m["visita_id"]], [float(m["neutral"])], elo)
        filas.append(dict(fecha=m["fecha"].date(), competicion=m["competicion"], temporada=m["temporada"], fase=m["fase"],
                          local=m["local_id"], visita=m["visita_id"], lambda_l=float(ll[0]),
                          lambda_v=float(lv[0]), goles_et=int((m["gl120"] - m["gl90"]) + (m["gv120"] - m["gv90"]))))
    return pd.DataFrame(filas)


def casos_selecciones() -> pd.DataFrame:
    """Fases finales continentales 2014 → 2025 con prórroga; λ de las predicciones de tuning."""
    preds = pd.read_parquet(INTERIM / "preds_int" / "preds_dc_int__neutral=True__rho=True_tuning.parquet")
    inter = pd.read_parquet(INTERIM / "internacional.parquet")[["id_partido", "gl90", "gv90", "gl120", "gv120"]]
    df = preds[["id_partido", "fecha", "torneo", "local_id", "visita_id", "lambda_l", "lambda_v"]].merge(
        inter, on="id_partido")
    df = df[df["gl120"].notna()].copy()
    df["goles_et"] = ((df["gl120"] - df["gl90"]) + (df["gv120"] - df["gv90"])).astype(int)
    return df.rename(columns={"local_id": "local", "visita_id": "visita"})[
        ["fecha", "torneo", "local", "visita", "lambda_l", "lambda_v", "goles_et"]]


def resumen(df: pd.DataFrame) -> dict:
    return kappa_mle(df["goles_et"], (df["lambda_l"] + df["lambda_v"]) / 3)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--detalle", action="store_true", help="imprimir los partidos uno por uno")
    a = ap.parse_args(argv)
    grupos = {"clubes (UCL y UEL 2011-12 → 2020-21)": casos_clubes(),
              "selecciones (continentales 2014 → 2025; SESGADO, solo control)": casos_selecciones()}
    for nombre, df in grupos.items():
        r = resumen(df)
        dentro = r["ic"][0] <= KAPPA_MOTOR <= r["ic"][1]
        print(f"{nombre}: n = {r['n']}, goles en prórroga = {r['goles']}, Σ(λL+λV)/3 = {r['base']:.2f} → "
              f"κ̂ = {r['kappa']:.2f} [{r['ic'][0]:.2f}, {r['ic'][1]:.2f}]; κ = {KAPPA_MOTOR} "
              f"{'dentro' if dentro else 'FUERA'} del IC")
        if a.detalle:
            print(df.to_string(index=False, float_format=lambda v: f"{v:.3f}"))


if __name__ == "__main__":
    main()
