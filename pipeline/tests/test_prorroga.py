"""κ de la prórroga (MODELO §7.4): estimador de máxima verosimilitud e IC de Garwood."""

import numpy as np
import pytest
from scipy.stats import chi2

from simchamp.evaluacion.prorroga import kappa_mle


def test_kappa_mle_formula_cerrada():
    # X = (2, 1, 0), b = (1, 0.5, 0.5): κ̂ = ΣX/Σb = 3/2; IC = [χ²(.025; 6)/2, χ²(.975; 8)/2] / 2
    r = kappa_mle([2, 1, 0], [1.0, 0.5, 0.5])
    assert r["kappa"] == pytest.approx(1.5)
    assert r["ic"][0] == pytest.approx(chi2.ppf(0.025, 6) / 4)
    assert r["ic"][1] == pytest.approx(chi2.ppf(0.975, 8) / 4)
    assert r["ic"][0] < r["kappa"] < r["ic"][1]


def test_kappa_mle_sin_goles_y_entradas_invalidas():
    r = kappa_mle([0, 0], [0.8, 0.7])
    assert r["kappa"] == 0 and r["ic"][0] == 0 and r["ic"][1] > 0
    with pytest.raises(ValueError):
        kappa_mle([1, 2], [0.5])
    with pytest.raises(ValueError):
        kappa_mle([1], [0.0])


def test_kappa_mle_recupera_el_valor_simulado():
    rng = np.random.default_rng(2026)
    b = rng.uniform(0.5, 1.2, 20000)
    x = rng.poisson(0.8 * b)
    r = kappa_mle(x, b)
    assert abs(r["kappa"] - 0.8) < 0.02 and r["ic"][0] < 0.8 < r["ic"][1]
