import numpy as np
import pytest
from scipy.stats import poisson

from simchamp.modelos import matriz as MZ


def test_pmf_recurrencia_igual_a_scipy():
    lam = np.array([0.3, 1.4, 2.9])
    np.testing.assert_allclose(MZ.poisson_pmf(lam), poisson.pmf(np.arange(11), lam[:, None]),
                               rtol=1e-13)


def test_rho_cero_es_producto_de_poisson():
    m = MZ.matriz(1.6, 1.1, 0.0)
    ref = np.outer(poisson.pmf(np.arange(11), 1.6), poisson.pmf(np.arange(11), 1.1))
    np.testing.assert_allclose(m, ref / ref.sum(), rtol=1e-12)


def test_tau_en_las_cuatro_celdas():
    ll, lv, rho = 1.3, 0.9, -0.12
    base = MZ.matriz(ll, lv, 0.0)
    m = MZ.matriz(ll, lv, rho)
    # Sin renormalizar, el cociente celda a celda es τ; con renormalización, τ/k con k común.
    r = m / base
    k = r[5, 5]  # τ = 1 fuera de las 4 celdas
    np.testing.assert_allclose(r[0, 0] / k, 1 - ll * lv * rho, rtol=1e-12)
    np.testing.assert_allclose(r[0, 1] / k, 1 + ll * rho, rtol=1e-12)
    np.testing.assert_allclose(r[1, 0] / k, 1 + lv * rho, rtol=1e-12)
    np.testing.assert_allclose(r[1, 1] / k, 1 - rho, rtol=1e-12)


def test_vectorizado_igual_a_escalar():
    ll, lv, rho = np.array([0.8, 1.5, 2.2]), np.array([1.9, 1.0, 0.4]), np.array([-0.1, 0.0, 0.05])
    mv = MZ.matriz(ll, lv, rho)
    for i in range(3):
        np.testing.assert_array_equal(mv[i], MZ.matriz(ll[i], lv[i], rho[i]))


def test_suma_uno_y_1x2():
    m = MZ.matriz(np.array([1.2, 3.0]), np.array([1.2, 0.5]), -0.08)
    np.testing.assert_allclose(m.sum(axis=(1, 2)), 1.0, atol=1e-15)
    p = MZ.prob_1x2(m)
    np.testing.assert_allclose(p.sum(axis=1), 1.0, atol=1e-15)
    assert p[0, 0] == pytest.approx(p[0, 2])  # simétrico
    assert p[1, 0] > 0.8


def test_over_y_goles_esperados():
    m = MZ.matriz(1.5, 1.0, 0.0)
    assert MZ.prob_over(m) == pytest.approx(1 - poisson.cdf(2, 2.5), abs=1e-6)
    el, ev = MZ.goles_esperados(m)
    assert el == pytest.approx(1.5, abs=1e-5) and ev == pytest.approx(1.0, abs=1e-5)


def test_cotas_rho():
    lo, hi = MZ.cotas_rho(2.0, 0.5)
    assert lo == pytest.approx(-0.5) and hi == pytest.approx(1.0)
