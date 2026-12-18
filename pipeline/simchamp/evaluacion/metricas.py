"""Métricas de evaluación de pronósticos 1X2 — MODELO §8.

Convención: p es una matriz (n, 3) con columnas (local, empate, visita) y o es un vector de
enteros con el resultado a 90': 0 = gana el local, 1 = empate, 2 = gana la visita.

    RPS   = ½ [(p_L − o_L)² + (p_L + p_E − o_L − o_E)²]        (r = 3 categorías ordenadas)
    LogL  = −ln p_o                                            (probabilidad del resultado real)
    Brier = Σ_m (p_m − o_m)²                                   (rango 0–2)

Todas devuelven el valor POR PARTIDO (vector); el promedio y su IC se sacan con bootstrap.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

N_BOOT = 2000
SEMILLA = 2026


def resultado(gl, gv) -> np.ndarray:
    """0 si gana el local, 1 si empatan, 2 si gana la visita (marcador a 90')."""
    gl, gv = np.asarray(gl, dtype=float), np.asarray(gv, dtype=float)
    return np.where(gl > gv, 0, np.where(gl == gv, 1, 2))


def _one_hot(o: np.ndarray) -> np.ndarray:
    o = np.asarray(o, dtype=int)
    m = np.zeros((len(o), 3))
    m[np.arange(len(o)), o] = 1.0
    return m


def rps(p, o) -> np.ndarray:
    """RPS por partido: ½ Σ_{k=1}^{2} (P_acum,k − O_acum,k)²."""
    p, oh = np.asarray(p, dtype=float), _one_hot(o)
    cp, co = np.cumsum(p, axis=1)[:, :2], np.cumsum(oh, axis=1)[:, :2]
    return 0.5 * np.sum((cp - co) ** 2, axis=1)


def log_loss(p, o, piso: float = 1e-15) -> np.ndarray:
    """−ln(probabilidad asignada al resultado real), con piso para no dar infinito."""
    p = np.asarray(p, dtype=float)
    return -np.log(np.clip(p[np.arange(len(p)), np.asarray(o, dtype=int)], piso, 1.0))


def brier(p, o) -> np.ndarray:
    """Σ_m (p_m − 1{m = o})², rango 0–2."""
    return np.sum((np.asarray(p, dtype=float) - _one_hot(o)) ** 2, axis=1)


def bootstrap_ic(x, n_boot: int = N_BOOT, semilla: int = SEMILLA, alfa: float = 0.05,
                 bloque: int = 200) -> tuple[float, float, float]:
    """(media, límite inferior, límite superior) del IC bootstrap percentil (remuestreo por partido)."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(semilla)
    medias = np.empty(n_boot)
    for i in range(0, n_boot, bloque):
        k = min(bloque, n_boot - i)
        idx = rng.integers(0, len(x), size=(k, len(x)))
        medias[i:i + k] = x[idx].mean(axis=1)
    lo, hi = np.quantile(medias, [alfa / 2, 1 - alfa / 2])
    return float(x.mean()), float(lo), float(hi)


def bootstrap_diferencia(x_a, x_b, **kw) -> tuple[float, float, float]:
    """IC bootstrap de la diferencia media pareada (a − b) sobre los MISMOS partidos.

    Es más potente que comparar dos IC por separado: el ruido común de cada partido se cancela.
    """
    return bootstrap_ic(np.asarray(x_a, dtype=float) - np.asarray(x_b, dtype=float), **kw)


def diebold_mariano(x_a, x_b) -> tuple[float, float]:
    """Test de Diebold-Mariano (horizonte 1, partidos independientes) para d = pérdida_a − pérdida_b.

    DM = media(d) / sqrt(var(d) / n) ~ N(0, 1). Devuelve (DM, p-valor bilateral).
    DM < 0 → a tiene menor pérdida que b.
    """
    d = np.asarray(x_a, dtype=float) - np.asarray(x_b, dtype=float)
    n = len(d)
    sd = d.std(ddof=1)
    if n < 2 or sd == 0:
        return 0.0, 1.0
    dm = d.mean() / (sd / math.sqrt(n))
    p = math.erfc(abs(dm) / math.sqrt(2.0))
    return float(dm), float(p)


def calibracion(p, o, n_bins: int = 10) -> pd.DataFrame:
    """Curva de calibración por deciles, para cada resultado (L, E, V).

    Para el resultado m: se ordenan los partidos por p_m, se cortan en n_bins grupos de igual
    tamaño y se compara la probabilidad media pronosticada con la frecuencia observada.
    """
    p, oh = np.asarray(p, dtype=float), _one_hot(o)
    filas = []
    for m, nombre in enumerate(["local", "empate", "visita"]):
        orden = np.argsort(p[:, m], kind="stable")
        for b, idx in enumerate(np.array_split(orden, n_bins)):
            if len(idx) == 0:
                continue
            filas.append(dict(resultado=nombre, bin=b, n=len(idx),
                              p_media=float(p[idx, m].mean()), frecuencia=float(oh[idx, m].mean())))
    return pd.DataFrame(filas)


def resumen(p, o, **kw) -> dict:
    """n y, para RPS, log-loss y Brier, la media con su IC95 bootstrap (remuestreo por partido)."""
    r = rps(p, o)
    media, lo, hi = bootstrap_ic(r, **kw)
    ll, ll_lo, ll_hi = bootstrap_ic(log_loss(p, o), **kw)
    br, br_lo, br_hi = bootstrap_ic(brier(p, o), **kw)
    return dict(n=len(r), rps=media, rps_lo=lo, rps_hi=hi, log_loss=ll, log_loss_lo=ll_lo,
                log_loss_hi=ll_hi, brier=br, brier_lo=br_lo, brier_hi=br_hi)
