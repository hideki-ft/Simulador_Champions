import numpy as np
import pytest

from simchamp.modelos import mercado as MK


def test_potencia_suma_uno_y_es_potencia_de_q():
    o = np.array([[2.0, 3.5, 4.0], [1.25, 6.5, 13.0]])
    p = MK.potencia(o)
    np.testing.assert_allclose(p.sum(axis=1), 1.0, atol=1e-14)
    q = 1 / o
    k = np.log(p) / np.log(q)  # mismo exponente en las 3 celdas
    np.testing.assert_allclose(k[:, 0], k[:, 1], rtol=1e-9)
    np.testing.assert_allclose(k[:, 0], k[:, 2], rtol=1e-9)
    assert (k[:, 0] > 1).all()


def test_sin_margen_devuelve_lo_mismo():
    q = np.array([[0.5, 0.3, 0.2]])
    np.testing.assert_allclose(MK.potencia(1 / q), q, atol=1e-12)
    np.testing.assert_allclose(MK.shin(1 / (q * 1.000001)), q, atol=1e-5)


def test_corrige_favorito_longshot():
    o = np.array([[1.25, 6.5, 13.0]])
    q = 1 / o
    prop = q / q.sum()
    for p in (MK.potencia(o), MK.shin(o)):
        assert p[0, 0] > prop[0, 0] and p[0, 2] < prop[0, 2]


def test_nan_si_falta_una_cuota():
    p = MK.potencia(np.array([[2.0, np.nan, 3.0], [2.0, 3.4, 3.9]]))
    assert np.isnan(p[0]).all() and np.isfinite(p[1]).all()
    assert np.isnan(MK.shin(np.array([[2.0, np.nan, 3.0]]))).all()


def _p_modelo(ll, lv, rho):
    from simchamp.modelos import matriz as MZ
    m = MZ.matriz(ll, lv, rho)
    return MZ.prob_1x2(m), MZ.prob_over(m, 2.5)


def test_lambdas_implicitas_con_over_recuperan_las_lambdas():
    ll, lv, rho = np.array([1.9, 0.8, 1.3, 3.0]), np.array([0.7, 1.6, 1.3, 0.4]), np.array([-0.1, -0.05, 0.0, -0.08])
    p, pov = _p_modelo(ll, lv, rho)
    el, ev = MK.lambdas_implicitas(p, pov, rho, np.full(4, 1.4), np.full(4, 1.1))
    np.testing.assert_allclose(el, ll, rtol=1e-6)
    np.testing.assert_allclose(ev, lv, rtol=1e-6)


def test_lambdas_implicitas_sin_over_fijan_la_suma_del_modelo():
    ll, lv, rho = np.array([2.0, 0.9]), np.array([0.9, 1.5]), np.array([-0.1, -0.1])
    p, _ = _p_modelo(ll, lv, rho)
    suma = np.array([3.4, 2.2])
    el, ev = MK.lambdas_implicitas(p, np.full(2, np.nan), rho, suma * 0.5, suma * 0.5)
    np.testing.assert_allclose(el + ev, suma, rtol=1e-9)
    q, _ = _p_modelo(el, ev, rho)
    np.testing.assert_allclose(q[:, 0] - q[:, 2], p[:, 0] - p[:, 2], atol=1e-9)


def test_lambdas_implicitas_nan_sin_cuotas():
    el, ev = MK.lambdas_implicitas(np.full((1, 3), np.nan), [0.5], [0.0], [1.2], [1.0])
    assert np.isnan(el).all() and np.isnan(ev).all()


def test_mezcla_en_log_lambda_y_log_pool():
    ll, lv = MK.mezclar(np.array([2.0, 1.0]), np.array([1.0, 1.0]), np.array([1.0, np.nan]),
                        np.array([2.0, np.nan]), 0.5)
    np.testing.assert_allclose(ll, [np.sqrt(2.0), 1.0])
    np.testing.assert_allclose(lv, [np.sqrt(2.0), 1.0])
    p_dc = np.array([[0.5, 0.3, 0.2], [0.4, 0.3, 0.3]])
    p_mk = np.array([[0.3, 0.3, 0.4], [np.nan, np.nan, np.nan]])
    np.testing.assert_allclose(MK.log_pool(p_dc, p_mk, 0.0), p_dc)
    np.testing.assert_allclose(MK.log_pool(p_dc, p_mk, 1.0)[0], p_mk[0])
    q = MK.log_pool(p_dc, p_mk, 0.4)
    np.testing.assert_allclose(q.sum(axis=1), 1.0)
    np.testing.assert_allclose(q[1], p_dc[1])


def test_prob_over_sin_margen():
    np.testing.assert_allclose(MK.prob_over([2.0], [2.0]), [0.5])
    assert MK.prob_over([1.8], [2.1])[0] > 0.5
