"""Matriz de marcadores Dixon-Coles — MODELO §3.2 (y §7.3 del lado JS).

    P(x, y) = τ_ρ(x, y) · Pois(x; λ_L) · Pois(y; λ_V),   x, y = 0..10, renormalizada a 1
    τ(0,0) = 1 − λ_L·λ_V·ρ   τ(0,1) = 1 + λ_L·ρ   τ(1,0) = 1 + λ_V·ρ   τ(1,1) = 1 − ρ   resto = 1

Con ρ = 0 es el producto de dos Poisson independientes (Maher). La matriz se trunca en 10 goles
por lado y se renormaliza para que sume 1.

ALGORITMO EXACTO (motor/dixonColes.js lo replica operación por operación para la paridad a 1e-12):
    1. pmf_L[0] = exp(−λ_L);  pmf_L[k] = pmf_L[k−1] · λ_L / k   (k = 1..10). Igual para λ_V.
    2. P[x][y] = pmf_L[x] · pmf_V[y]                            (x = fila = goles del local)
    3. P[0][0] *= 1 − λ_L·λ_V·ρ;  P[0][1] *= 1 + λ_L·ρ;  P[1][0] *= 1 + λ_V·ρ;  P[1][1] *= 1 − ρ
    4. s = Σ_x Σ_y P[x][y] (fila por fila);  P[x][y] /= s
    5. p_L = Σ_{x>y} P,  p_E = Σ_{x=y} P,  p_V = Σ_{x<y} P
"""

from __future__ import annotations

import numpy as np

MAX_GOLES = 10


def poisson_pmf(lam, max_goles: int = MAX_GOLES) -> np.ndarray:
    """pmf de Poisson 0..max_goles por recurrencia (paso 1). lam escalar o vector → (..., max+1)."""
    lam = np.asarray(lam, dtype=float)
    out = np.empty(lam.shape + (max_goles + 1,))
    out[..., 0] = np.exp(-lam)
    for k in range(1, max_goles + 1):
        out[..., k] = out[..., k - 1] * lam / k
    return out


def cotas_rho(lam_l, lam_v) -> tuple[np.ndarray, np.ndarray]:
    """Rango de ρ con τ > 0 en las 4 celdas: max(−1/λ_L, −1/λ_V) < ρ < min(1, 1/(λ_L·λ_V))."""
    lam_l, lam_v = np.asarray(lam_l, dtype=float), np.asarray(lam_v, dtype=float)
    return np.maximum(-1.0 / lam_l, -1.0 / lam_v), np.minimum(1.0, 1.0 / (lam_l * lam_v))


def matriz(lam_l, lam_v, rho=0.0, max_goles: int = MAX_GOLES) -> np.ndarray:
    """Matriz de marcadores (pasos 1–4). Escalares → (11, 11); vectores de n → (n, 11, 11)."""
    lam_l, lam_v = np.asarray(lam_l, dtype=float), np.asarray(lam_v, dtype=float)
    rho = np.broadcast_to(np.asarray(rho, dtype=float), np.broadcast(lam_l, lam_v).shape)
    pl, pv = poisson_pmf(lam_l, max_goles), poisson_pmf(lam_v, max_goles)
    m = pl[..., :, None] * pv[..., None, :]
    m[..., 0, 0] *= 1.0 - lam_l * lam_v * rho
    m[..., 0, 1] *= 1.0 + lam_l * rho
    m[..., 1, 0] *= 1.0 + lam_v * rho
    m[..., 1, 1] *= 1.0 - rho
    return m / m.sum(axis=(-2, -1), keepdims=True)


def prob_1x2(m: np.ndarray) -> np.ndarray:
    """(…, 3) = (P(local), P(empate), P(visita)) desde la matriz (paso 5)."""
    n = m.shape[-1]
    x, y = np.indices((n, n))
    return np.stack([(m * (x > y)).sum(axis=(-2, -1)),
                     (m * (x == y)).sum(axis=(-2, -1)),
                     (m * (x < y)).sum(axis=(-2, -1))], axis=-1)


def prob_over(m: np.ndarray, linea: float = 2.5) -> np.ndarray:
    """P(goles totales > linea)."""
    n = m.shape[-1]
    x, y = np.indices((n, n))
    return (m * ((x + y) > linea)).sum(axis=(-2, -1))


def goles_esperados(m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """E[x] y E[y] de la matriz truncada."""
    g = np.arange(m.shape[-1])
    return (m.sum(axis=-1) * g).sum(axis=-1), (m.sum(axis=-2) * g).sum(axis=-1)
