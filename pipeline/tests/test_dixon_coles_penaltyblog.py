"""Paridad con penaltyblog (DixonColesGoalModel) con γ = δ = 0 y sin ridge — MODELO §3.3.

penaltyblog parametriza log λ_L = hfa + attack_i + defence_j con Σ attack = n_equipos (sin c).
Mapeo a nuestro θ: a = attack − media(attack), d = defence − media(defence),
c = media(attack) + media(defence), h = hfa, ρ = rho.

Tolerancias (documentadas en docs/decisiones.md):
1. Objetivo: la pérdida de penaltyblog y nuestra f(θ) difieren en una CONSTANTE (Σ φ log x!y!, que
   nosotros omitimos) para cualquier θ: se exige a 1e-8. Es la parte fuerte del test: misma
   verosimilitud, mismos pesos, misma τ.
2. Óptimo: penaltyblog usa SLSQP con una restricción de igualdad; con ftol = 1e-8 se detiene a
   ~0.03 unidades de log-verosimilitud del óptimo (con ftol ≤ 1e-10 agota las iteraciones). Por
   eso se exige: (a) nuestro θ̂ tiene una pérdida de penaltyblog ≤ la de su propio óptimo y
   (b) parámetros a 0.02 y probabilidades 1X2 a 0.005.
"""

import math

import numpy as np
import pandas as pd
import pytest

from simchamp.modelos import dixon_coles as DC
from simchamp.modelos import matriz as MZ

pb_models = pytest.importorskip("penaltyblog.models")


def _datos(semilla=7, n=12, vueltas=4):
    from test_dixon_coles import _muestrear

    rng = np.random.default_rng(semilla)
    eq = [f"e{k:02d}" for k in range(n)]
    a = rng.normal(0, 0.3, n); a -= a.mean()
    d = rng.normal(0, 0.25, n); d -= d.mean()
    c, h, rho = math.log(1.3), 0.25, -0.1
    pares = [(i, j) for _ in range(vueltas) for i in range(n) for j in range(n) if i != j]
    il = np.array([p[0] for p in pares]); iv = np.array([p[1] for p in pares])
    x, y = _muestrear(np.exp(c + h + a[il] + d[iv]), np.exp(c + a[iv] + d[il]), rho, rng)
    fechas = pd.Timestamp("2020-01-01") + pd.to_timedelta(np.arange(len(pares)) * 2, unit="D")
    return pd.DataFrame(dict(fecha=fechas, local_id=[eq[i] for i in il], visita_id=[eq[j] for j in iv],
                             gl90=x, gv90=y)), eq


@pytest.mark.parametrize("vida_media", [None, 365])
def test_paridad_con_penaltyblog(vida_media):
    df, eq = _datos()
    origen = df.fecha.max() + pd.Timedelta(days=1)
    cfg = DC.ConfigDC(rho=True, vida_media=vida_media)
    p = DC.ajustar(df, origen, cfg)
    w = None if vida_media is None else pb_models.dixon_coles_weights(
        df.fecha, xi=math.log(2) / vida_media, base_date=origen)
    m = pb_models.DixonColesGoalModel(df.gl90, df.gv90, df.local_id, df.visita_id, weights=w)
    m.fit(minimizer_options=dict(maxiter=20000, ftol=1e-8))
    pr = m.get_params()
    att = np.array([pr[f"attack_{e}"] for e in p.equipos])
    de = np.array([pr[f"defence_{e}"] for e in p.equipos])
    N = len(p.equipos)

    def a_pb(th):  # nuestro θ → vector de penaltyblog
        return np.concatenate([th[4:4 + N] + 1, th[4 + N:4 + 2 * N] + th[0] - 1, [th[1], th[3]]])

    def desde_pb(par):  # vector de penaltyblog → nuestro θ
        th = p._theta.copy()
        at, df_ = par[:N], par[N:2 * N]
        th[0], th[1], th[3] = at.mean() + df_.mean(), par[-2], par[-1]
        th[4:4 + N], th[4 + N:4 + 2 * N] = at - at.mean(), df_ - df_.mean()
        return th

    # 1. misma función objetivo salvo una constante, en varios θ (sin el ε numérico de la norma mínima)
    sin_eps = DC.ConfigDC(rho=True, vida_media=vida_media, eps=0.0)
    rng = np.random.default_rng(0)
    difs = []
    for _ in range(4):
        th = p._theta + rng.normal(0, 0.05, len(p._theta)) * (np.arange(len(p._theta)) != 2)
        th[3] = p.rho + rng.normal(0, 0.01)
        difs.append(m._loss_function(a_pb(th)) - DC.neg_loglik(th, p._datos, sin_eps)[0])
    difs.append(m._loss_function(m._params) - DC.neg_loglik(desde_pb(m._params), p._datos, sin_eps)[0])
    assert np.ptp(difs) < 1e-8

    # 2. nuestro óptimo es al menos tan bueno en SU pérdida, y los parámetros coinciden
    assert m._loss_function(a_pb(p._theta)) <= m._loss_function(m._params) + 1e-9
    assert p.h == pytest.approx(pr["home_advantage"], abs=0.02)
    assert p.rho == pytest.approx(pr["rho"], abs=0.02)
    assert p.c == pytest.approx(att.mean() + de.mean(), abs=0.02)
    np.testing.assert_allclose(p.a, att - att.mean(), atol=0.02)
    np.testing.assert_allclose(p.d, de - de.mean(), atol=0.02)
    for i, j in [(eq[0], eq[1]), (eq[5], eq[2]), (eq[11], eq[7])]:
        ll, lv = DC.lambdas(p, [i], [j])
        nuestro = MZ.prob_1x2(MZ.matriz(ll, lv, p.rho))[0]
        g = m.predict(i, j, max_goals=11)
        np.testing.assert_allclose(nuestro, [g.home_win, g.draw, g.away_win], atol=0.005)
