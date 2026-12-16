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
