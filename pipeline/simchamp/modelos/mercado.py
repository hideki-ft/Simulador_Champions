"""Mercado: probabilidades sin margen a partir de cuotas de cierre — MODELO §4.1.

Las cuotas decimales o_m de una casa suman más de 1 en probabilidad implícita (el margen o
"overround"): q_m = 1/o_m, Σ q_m = 1 + margen. Hay que repartir ese margen para obtener
probabilidades que sumen 1.

Método de potencia (Clarke, Kovalchik e Ingram 2017), el principal:

    p_m = q_m^k,   con k ≥ 1 tal que Σ_m q_m^k = 1   (k escalar, se busca por bisección)

Como q < 1, elevar a k > 1 achica más a las probabilidades chicas: corrige el sesgo
favorito–longshot (las casas recargan más el margen en el no favorito). Si Σq < 1 (cuotas de
varias casas, raro), el mismo k < 1 reparte el faltante.

Shin (1993), como control de sensibilidad: supone una fracción z de apostadores con
información privilegiada y da

    p_m = [√(z² + 4(1 − z)·q_m²/Q) − z] / (2(1 − z)),   Q = Σ q_m,   z tal que Σ p_m = 1

No se usa la normalización proporcional q_m/Q (MODELO §4.1: sesgo favorito–longshot).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ITER = 200


def _q(cuotas) -> np.ndarray:
    c = np.asarray(cuotas, dtype=float)
    return 1.0 / c


def potencia(cuotas) -> np.ndarray:
    """Probabilidades sin margen por el método de potencia. cuotas (n, m) → (n, m); NaN si falta alguna."""
    q = np.atleast_2d(_q(cuotas))
    validas = np.all(np.isfinite(q) & (q > 0) & (q < 1), axis=1)
    lo = np.full(len(q), 0.05)
    hi = np.full(len(q), 20.0)
    qv = np.where(validas[:, None], q, 0.5)
    for _ in range(ITER):  # Σ q^k decrece con k: bisección
        k = 0.5 * (lo + hi)
        s = np.sum(qv ** k[:, None], axis=1)
        mayor = s > 1.0
        lo = np.where(mayor, k, lo)
        hi = np.where(mayor, hi, k)
    k = 0.5 * (lo + hi)
    p = qv ** k[:, None]
    p /= p.sum(axis=1, keepdims=True)  # elimina el error residual de la bisección (~1e-16)
    p[~validas] = np.nan
    return p


def shin(cuotas) -> np.ndarray:
    """Probabilidades sin margen por el método de Shin (control de sensibilidad)."""
    q = np.atleast_2d(_q(cuotas))
    validas = np.all(np.isfinite(q) & (q > 0), axis=1) & (np.nansum(q, axis=1) > 1.0)
    qv = np.where(validas[:, None], q, 0.4)
    Q = qv.sum(axis=1, keepdims=True)

    def p_de(z):
        z = z[:, None]
        return (np.sqrt(z ** 2 + 4 * (1 - z) * qv ** 2 / Q) - z) / (2 * (1 - z))

    lo, hi = np.zeros(len(q)), np.full(len(q), 0.5)
    for _ in range(ITER):  # Σ p decrece con z
        z = 0.5 * (lo + hi)
        mayor = p_de(z).sum(axis=1) > 1.0
        lo = np.where(mayor, z, lo)
        hi = np.where(mayor, hi, z)
    p = p_de(0.5 * (lo + hi))
    p /= p.sum(axis=1, keepdims=True)
    p[~validas] = np.nan
    return p


class Mercado:
    """Benchmark para el walk-forward: 1X2 sin margen de las cuotas de cierre del propio partido.

    Las cuotas de cierre se fijan justo antes del pitazo, así que no hay fuga. Sin cuotas → NaN
    (la UCL no tiene cuotas en las fuentes actuales: el benchmark se reporta sobre ligas).
    """

    nombre = "mercado"

    def __init__(self, metodo: str = "potencia"):
        if metodo not in ("potencia", "shin"):
            raise ValueError(metodo)
        self.metodo = metodo

    def config(self) -> dict:
        return dict(metodo=self.metodo)

    def ajustar(self, train, origen, ctx=None):
        f = potencia if self.metodo == "potencia" else shin

        def predecir(obj: pd.DataFrame) -> pd.DataFrame:
            p = f(obj[["cuota_l", "cuota_e", "cuota_v"]].to_numpy(dtype=float, na_value=np.nan))
            nan = np.full(len(obj), np.nan)
            return pd.DataFrame(dict(p_l=p[:, 0], p_e=p[:, 1], p_v=p[:, 2], lambda_l=nan,
                                     lambda_v=nan), index=obj.index)

        return predecir


# ------------------------------------------------------------------ λ implícitos (MODELO §4.2)

def prob_over(cuota_over, cuota_under) -> np.ndarray:
    """P(más de 2.5 goles) sin margen: método de potencia sobre el mercado de 2 resultados."""
    o = np.column_stack([np.asarray(cuota_over, float), np.asarray(cuota_under, float)])
    return potencia(o)[:, 0]


def _probs(u, v, rho):
    """(P_L, P_V, P_over) de la matriz Dixon-Coles con λ_L = e^u, λ_V = e^v (ρ recortado a τ > 0)."""
    from simchamp.modelos import matriz as MZ

    ll, lv = np.exp(u), np.exp(v)
    lo, hi = MZ.cotas_rho(ll, lv)
    m = MZ.matriz(ll, lv, np.clip(rho, 0.999 * lo, 0.999 * hi))
    p = MZ.prob_1x2(m)
    return p[:, 0], p[:, 2], MZ.prob_over(m, 2.5)


def _con_over(p1x2, p_ov, rho, u, v, iteraciones=40):
    """Gauss-Newton amortiguado (Levenberg) por partido, vectorizado, en (u, v) = (log λ_L, log λ_V).

    Residuos r = (P_L − p_L, P_V − p_V, P_over − p_over): 3 ecuaciones y 2 incógnitas, mínimos
    cuadrados. Jacobiano J (3×2) por diferencias finitas; paso Δ = −(JᵀJ + μI)⁻¹ Jᵀ r.
    """
    obj = np.column_stack([p1x2[:, 0], p1x2[:, 2], p_ov])
    h, mu = 1e-6, 1e-8
    for _ in range(iteraciones):
        r = np.column_stack(_probs(u, v, rho)) - obj
        ju = (np.column_stack(_probs(u + h, v, rho)) - obj - r) / h
        jv = (np.column_stack(_probs(u, v + h, rho)) - obj - r) / h
        a11 = (ju * ju).sum(1) + mu
        a12 = (ju * jv).sum(1)
        a22 = (jv * jv).sum(1) + mu
        b1, b2 = (ju * r).sum(1), (jv * r).sum(1)
        det = a11 * a22 - a12 ** 2
        du = -(a22 * b1 - a12 * b2) / det
        dv = -(a11 * b2 - a12 * b1) / det
        paso = np.maximum(1.0, np.hypot(du, dv) / 0.5)  # paso máximo 0.5 en log λ
        u, v = u + du / paso, v + dv / paso
        if np.nanmax(np.abs(np.r_[du, dv])) < 1e-10:
            break
    return u, v


def _suma_fija(p1x2, rho, suma, iteraciones=60):
    """Sin O/U: λ_L + λ_V = suma (la del modelo) y se ajusta el reparto s = λ_L/suma para que
    P_L − P_V del modelo iguale p_L − p_V del mercado (monótono en s: bisección)."""
    obj = p1x2[:, 0] - p1x2[:, 2]
    lo, hi = np.full(len(suma), 1e-4), np.full(len(suma), 1 - 1e-4)
    for _ in range(iteraciones):
        s = 0.5 * (lo + hi)
        pl, pv, _ = _probs(np.log(s * suma), np.log((1 - s) * suma), rho)
        mayor = (pl - pv) > obj
        hi = np.where(mayor, s, hi)
        lo = np.where(mayor, lo, s)
    s = 0.5 * (lo + hi)
    return np.log(s * suma), np.log((1 - s) * suma)


def lambdas_implicitas(p1x2, p_ov, rho, lam_l_modelo, lam_v_modelo) -> tuple[np.ndarray, np.ndarray]:
    """λ implícitos de mercado (MODELO §4.2) para n partidos.

    p1x2 (n, 3) sin margen; p_ov (n,) P(over 2.5) sin margen o NaN; rho (n,) ρ̂ del modelo;
    λ del modelo: arranque del ajuste y, si no hay O/U, la suma fija. Sin 1X2 → NaN.
    """
    p1x2 = np.atleast_2d(np.asarray(p1x2, float))
    n = len(p1x2)
    p_ov = np.broadcast_to(np.asarray(p_ov, float), (n,))
    rho = np.broadcast_to(np.asarray(rho, float), (n,))
    ll0 = np.broadcast_to(np.asarray(lam_l_modelo, float), (n,))
    lv0 = np.broadcast_to(np.asarray(lam_v_modelo, float), (n,))
    u, v = np.full(n, np.nan), np.full(n, np.nan)
    hay = np.isfinite(p1x2).all(axis=1)
    con = hay & np.isfinite(p_ov)
    sin = hay & ~np.isfinite(p_ov)
    if con.any():
        u[con], v[con] = _con_over(p1x2[con], p_ov[con], rho[con], np.log(ll0[con]), np.log(lv0[con]))
    if sin.any():
        u[sin], v[sin] = _suma_fija(p1x2[sin], rho[sin], ll0[sin] + lv0[sin])
    return np.exp(u), np.exp(v)


# ------------------------------------------------------------------ mezcla (MODELO §4.3)

def mezclar(lam_dc_l, lam_dc_v, lam_mk_l, lam_mk_v, w: float) -> tuple[np.ndarray, np.ndarray]:
    """log λ_mix = (1 − w)·log λ_DC + w·log λ_mkt. Sin λ de mercado (NaN) → λ_DC puro."""
    ll = np.exp((1 - w) * np.log(lam_dc_l) + w * np.log(lam_mk_l))
    lv = np.exp((1 - w) * np.log(lam_dc_v) + w * np.log(lam_mk_v))
    sin = ~np.isfinite(ll) | ~np.isfinite(lv)
    return np.where(sin, lam_dc_l, ll), np.where(sin, lam_dc_v, lv)


def log_pool(p_dc, p_mkt, w: float) -> np.ndarray:
    """Control (MODELO §4.3): p ∝ p_DC^(1−w) · p_mkt^w sobre el 1X2. Sin mercado → p_DC."""
    p_dc, p_mkt = np.asarray(p_dc, float), np.asarray(p_mkt, float)
    p = p_dc ** (1 - w) * np.where(np.isfinite(p_mkt), p_mkt, 1.0) ** w
    p = p / p.sum(axis=1, keepdims=True)
    return np.where(np.isfinite(p_mkt).all(axis=1, keepdims=True), p, p_dc)


# ------------------------------------------------------------------ mezcla sobre un walk-forward

def preparar_mezcla(preds: pd.DataFrame, partidos: pd.DataFrame) -> pd.DataFrame:
    """Une las predicciones walk-forward del modelo con las cuotas de cierre del propio partido y
    calcula p_mkt (potencia) y λ_mkt (§4.2, con el ρ̂ del modelo en ese origen). Sin fuga: λ_DC sale
    del walk-forward (congelado en el origen) y la cuota de cierre se fija antes del pitazo."""
    cols = ["id_partido", "cuota_l", "cuota_e", "cuota_v", "cuota_over25", "cuota_under25"]
    df = preds.merge(partidos[cols], on="id_partido", how="left")
    cu = df[["cuota_l", "cuota_e", "cuota_v"]].to_numpy(dtype=float, na_value=np.nan)
    p_mkt = potencia(cu)
    p_ov = prob_over(df["cuota_over25"].to_numpy(dtype=float, na_value=np.nan),
                     df["cuota_under25"].to_numpy(dtype=float, na_value=np.nan))
    rho = df["rho"].to_numpy(dtype=float) if "rho" in df else np.zeros(len(df))
    ll, lv = lambdas_implicitas(p_mkt, p_ov, np.nan_to_num(rho), df["lambda_l"].to_numpy(float),
                                df["lambda_v"].to_numpy(float))
    df["pm_l"], df["pm_e"], df["pm_v"] = p_mkt[:, 0], p_mkt[:, 1], p_mkt[:, 2]
    df["lam_mk_l"], df["lam_mk_v"] = ll, lv
    df["con_ou"] = np.isfinite(p_ov) & np.isfinite(p_mkt).all(axis=1)
    return df


def aplicar(df: pd.DataFrame, w: float, metodo: str = "log_lambda") -> pd.DataFrame:
    """Predicciones mezcladas (mismas columnas que el walk-forward). Sin cuotas → el modelo puro."""
    from simchamp.modelos import matriz as MZ

    out = df.copy()
    if metodo == "log_lambda":
        ll, lv = mezclar(df["lambda_l"].to_numpy(float), df["lambda_v"].to_numpy(float),
                         df["lam_mk_l"].to_numpy(float), df["lam_mk_v"].to_numpy(float), w)
        rho = np.nan_to_num(df["rho"].to_numpy(float)) if "rho" in df else np.zeros(len(df))
        lo, hi = MZ.cotas_rho(ll, lv)
        p = MZ.prob_1x2(MZ.matriz(ll, lv, np.clip(rho, 0.999 * lo, 0.999 * hi)))
        out["lambda_l"], out["lambda_v"] = ll, lv
    elif metodo == "log_pool":
        p = log_pool(df[["p_l", "p_e", "p_v"]].to_numpy(float), df[["pm_l", "pm_e", "pm_v"]].to_numpy(float), w)
    else:
        raise ValueError(metodo)
    out["p_l"], out["p_e"], out["p_v"] = p[:, 0], p[:, 1], p[:, 2]
    return out


REJILLA_W = np.round(np.arange(0, 1.0001, 0.05), 2)


def main(argv=None) -> None:
    """Calibra (tuning) o aplica (holdout, con w fijo) la mezcla sobre un walk-forward guardado.

    python -m simchamp.modelos.mercado --base <etiqueta> --split tuning --rejilla
    python -m simchamp.modelos.mercado --base <etiqueta> --split holdout --w 0.30 --confirmar-holdout
    """
    import argparse
    import sys

    from simchamp.evaluacion import metricas
    from simchamp.evaluacion.walk_forward import (INTERIM, UEFA, commit_actual, exigir_arbol_limpio, guardar,
                                                  leer_meta, registrar_holdout, ruta_preds)

    ap = argparse.ArgumentParser(description=main.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True)
    ap.add_argument("--split", required=True, choices=["tuning", "holdout"])
    ap.add_argument("--rejilla", action="store_true", help="elige w por RPS en ligas con cuota (solo tuning)")
    ap.add_argument("--w", type=float, default=None)
    ap.add_argument("--w-pool", type=float, default=None, help="w del control log-pool (por defecto el de --w)")
    ap.add_argument("--confirmar-holdout", action="store_true")
    ap.add_argument("--nota", default="")
    a = ap.parse_args(argv)
    if a.split == "holdout" and (a.rejilla or not a.confirmar_holdout or a.w is None):
        raise SystemExit("En el holdout w va fijo desde tuning: --w <valor> --confirmar-holdout (sin --rejilla).")
    if a.split == "holdout":
        exigir_arbol_limpio()
    ruta = ruta_preds(a.base, a.split)
    preds, meta = pd.read_parquet(ruta), leer_meta(ruta)
    df = preparar_mezcla(preds, pd.read_parquet(INTERIM / "partidos.parquet"))
    liga = ~df["competicion"].isin(UEFA) & df[["pm_l", "pm_e", "pm_v"]].notna().all(axis=1)
    print(f"{a.base} · {a.split}: {int(liga.sum())} partidos de liga con cuota "
          f"({int((liga & df['con_ou']).sum())} con O/U 2.5)")

    def rps(d):
        return float(metricas.rps(d.loc[liga, ["p_l", "p_e", "p_v"]].to_numpy(), d.loc[liga, "resultado"]).mean())

    w_l, w_p = a.w, a.w_pool if a.w_pool is not None else a.w
    if a.rejilla:
        filas = [(w, rps(aplicar(df, w, "log_lambda")), rps(aplicar(df, w, "log_pool"))) for w in REJILLA_W]
        print("| w | RPS log-λ | RPS log-pool |\n|---|---|---|")
        for w, r1, r2 in filas:
            print(f"| {w:.2f} | {r1:.5f} | {r2:.5f} |")
        w_l = min(filas, key=lambda f: f[1])[0]
        w_p = min(filas, key=lambda f: f[2])[0]
        print(f"→ w log-λ = {w_l:.2f} · w log-pool = {w_p:.2f}")
    comando = "python -m simchamp.modelos.mercado " + " ".join(argv if argv is not None else sys.argv[1:])
    for metodo, w, suf in (("log_lambda", w_l, "mkt"), ("log_pool", w_p, "pool")):
        out = aplicar(df, w, metodo)
        etq = f"{a.base}+{suf}__w={w:.2f}"
        m = dict(etiqueta=etq, modelo=f"{meta.get('modelo', '?')}+mercado", base=a.base,
                 params={**meta.get("params", {}), "w": w, "metodo": metodo}, split=a.split,
                 commit=commit_actual(), fecha_corrida=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
                 nota=a.nota, comando=comando)
        guardar(out[preds.columns.tolist()], ruta_preds(etq, a.split), m)
        if a.split == "holdout":
            u = out[out["competicion"] == "UCL"]
            res = metricas.resumen(u[["p_l", "p_e", "p_v"]].to_numpy(), u["resultado"].to_numpy())
            registrar_holdout(m, res)
        print(f"→ {etq}: RPS ligas con cuota {rps(out):.5f}")


if __name__ == "__main__":
    main()
