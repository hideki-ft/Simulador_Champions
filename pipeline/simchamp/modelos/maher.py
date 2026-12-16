"""Línea base A — Maher (1982): Poisson log-lineal por máxima verosimilitud, sin decaimiento.

MODELO §3.4 paso 1 (el punto de partida de la ablación de Dixon-Coles).

    log λ_L = c + h + a_i + d_j          (i = local, j = visita)
    log λ_V = c     + a_j + d_i
    goles_L ~ Poisson(λ_L),  goles_V ~ Poisson(λ_V),  independientes (ρ = 0)

Qué es cada cosa:
    c  escalar  nivel base de goles (log de los goles medios de un equipo promedio)
    h  escalar  ventaja de local (se aplica a TODOS los partidos, también en sede neutral:
                la sede neutral entra recién en el paso 5 de la ablación)
    a  vector   ataque, uno por equipo (a_i > 0 → marca más que el promedio)
    d  vector   debilidad defensiva, uno por equipo (d_j > 0 → recibe más que el promedio)

Se estima θ = (c, h, a, d) maximizando, con el MISMO peso para cada partido de la ventana
[origen − ventana_dias, origen):

    ℓ(θ) = Σ_k [x_k·log λ_L,k − λ_L,k + y_k·log λ_V,k − λ_V,k] − ε·(Σ a_i² + Σ d_i²)

ε = 1e-6 es solo numérico: el modelo tiene dos direcciones libres (a + k con c − k, y d + k con
c − k) que no cambian ninguna λ; ε elige la de norma mínima, que equivale a Σa = Σd = 0. No
encoge nada apreciable (el ridge "de verdad" es el paso 3 de la ablación). Al final se centra
a y d exactamente.

Mínimo de partidos: sin ridge, un equipo con 1–2 partidos en la ventana da estimaciones
degeneradas (p. ej. un solo 0-0 → a, d → −∞ y λ ≈ 0 en ambos sentidos). Por eso solo entran al
ajuste los partidos entre equipos con al menos `min_partidos` partidos en la ventana; el resto se
pronostica como equipo promedio (a = d = 0). Es la práctica habitual para una línea base sin
prior y la hace más competitiva, no menos (docs/decisiones.md).

Gradiente analítico (r = λ − goles observados):
    ∂(−ℓ)/∂c = Σ r_L + Σ r_V      ∂(−ℓ)/∂h = Σ r_L
    ∂(−ℓ)/∂a_i = Σ_{i local} r_L + Σ_{i visita} r_V + 2ε a_i
    ∂(−ℓ)/∂d_j = Σ_{j visita} r_L + Σ_{j local} r_V + 2ε d_j
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from simchamp.modelos import matriz as MZ

EPS = 1e-6


@dataclass
class ParamsMaher:
    c: float
    h: float
    equipos: list[str]
    a: np.ndarray
    d: np.ndarray

    def indice(self) -> dict[str, int]:
        return {e: k for k, e in enumerate(self.equipos)}


def neg_loglik(theta: np.ndarray, il: np.ndarray, iv: np.ndarray, x: np.ndarray, y: np.ndarray,
               n: int, eps: float = EPS) -> tuple[float, np.ndarray]:
    """−ℓ(θ) y su gradiente (sin la constante Σ log x!)."""
    c, h, a, d = theta[0], theta[1], theta[2:2 + n], theta[2 + n:]
    eta_l = c + h + a[il] + d[iv]
    eta_v = c + a[iv] + d[il]
    lam_l, lam_v = np.exp(eta_l), np.exp(eta_v)
    f = np.sum(lam_l - x * eta_l) + np.sum(lam_v - y * eta_v) + eps * (a @ a + d @ d)
    r_l, r_v = lam_l - x, lam_v - y
    g = np.empty_like(theta)
    g[0] = r_l.sum() + r_v.sum()
    g[1] = r_l.sum()
    g[2:2 + n] = np.bincount(il, r_l, n) + np.bincount(iv, r_v, n) + 2 * eps * a
    g[2 + n:] = np.bincount(iv, r_l, n) + np.bincount(il, r_v, n) + 2 * eps * d
    return float(f), g


def ajustar(train: pd.DataFrame, eps: float = EPS, inicial: ParamsMaher | None = None) -> ParamsMaher:
    """MLE de (c, h, a, d) con L-BFGS-B. `inicial` permite arrancar desde el ajuste anterior."""
    equipos = sorted(set(train["local_id"]) | set(train["visita_id"]))
    idx = {e: k for k, e in enumerate(equipos)}
    n = len(equipos)
    il = train["local_id"].map(idx).to_numpy()
    iv = train["visita_id"].map(idx).to_numpy()
    x = train["gl90"].to_numpy(dtype=float)
    y = train["gv90"].to_numpy(dtype=float)
    theta0 = np.zeros(2 + 2 * n)
    theta0[0] = np.log(max((x.mean() + y.mean()) / 2, 0.1))
    if inicial is not None:
        prev = inicial.indice()
        theta0[0], theta0[1] = inicial.c, inicial.h
        for e, k in idx.items():
            if e in prev:
                theta0[2 + k] = inicial.a[prev[e]]
                theta0[2 + n + k] = inicial.d[prev[e]]
    res = minimize(neg_loglik, theta0, args=(il, iv, x, y, n, eps), jac=True, method="L-BFGS-B",
                   options=dict(maxiter=10000, maxfun=20000, ftol=1e-13, gtol=1e-7))
    th = res.x
    a, d = th[2:2 + n].copy(), th[2 + n:].copy()
    c = th[0] + a.mean() + d.mean()
    a -= a.mean()
    d -= d.mean()
    return ParamsMaher(c=float(c), h=float(th[1]), equipos=equipos, a=a, d=d)


def filtrar_min_partidos(df: pd.DataFrame, m: int) -> pd.DataFrame:
    """Deja los partidos en que ambos equipos tienen ≥ m partidos en `df` (una pasada)."""
    if m <= 0:
        return df
    n = pd.concat([df["local_id"], df["visita_id"]]).value_counts()
    ok = n[n >= m].index
    return df[df["local_id"].isin(ok) & df["visita_id"].isin(ok)]


def lambdas(p: ParamsMaher, local, visita) -> tuple[np.ndarray, np.ndarray]:
    """λ_L, λ_V para pares (local, visita). Equipo desconocido → a = d = 0."""
    idx = p.indice()
    a = np.append(p.a, 0.0)
    d = np.append(p.d, 0.0)
    il = np.array([idx.get(e, -1) for e in local])
    iv = np.array([idx.get(e, -1) for e in visita])
    return np.exp(p.c + p.h + a[il] + d[iv]), np.exp(p.c + a[iv] + d[il])


class Maher:
    """Adaptador para el walk-forward: ventana fija sin pesos, ρ = 0."""

    nombre = "maher"

    def __init__(self, ventana_dias: int = 730, min_partidos: int = 10, eps: float = EPS):
        self.ventana_dias = int(ventana_dias)
        self.min_partidos = int(min_partidos)
        self.eps = float(eps)
        self._previo: ParamsMaher | None = None
        self.ultimo: ParamsMaher | None = None

    def config(self) -> dict:
        return dict(ventana_dias=self.ventana_dias, min_partidos=self.min_partidos, eps=self.eps)

    def ajustar(self, train: pd.DataFrame, origen, ctx=None):
        t = pd.Timestamp(origen)
        ventana = filtrar_min_partidos(train[train["fecha"] >= t - pd.Timedelta(days=self.ventana_dias)],
                                       self.min_partidos)
        p = ajustar(ventana, self.eps, self._previo)
        self._previo = self.ultimo = p

        def predecir(obj: pd.DataFrame) -> pd.DataFrame:
            lam_l, lam_v = lambdas(p, obj["local_id"], obj["visita_id"])
            prob = MZ.prob_1x2(MZ.matriz(lam_l, lam_v, 0.0))
            return pd.DataFrame(dict(p_l=prob[:, 0], p_e=prob[:, 1], p_v=prob[:, 2],
                                     lambda_l=lam_l, lambda_v=lam_v), index=obj.index)

        return predecir
