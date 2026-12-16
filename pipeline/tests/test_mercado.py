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
