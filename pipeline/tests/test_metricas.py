import numpy as np
import pytest

from simchamp.evaluacion import metricas as M


def test_rps_valores_de_referencia():
    # MODELO §8: (0.5, 0.3, 0.2) → 0.145 si gana el local, 0.445 si gana la visita.
    p = np.array([[0.5, 0.3, 0.2], [0.5, 0.3, 0.2]])
    np.testing.assert_allclose(M.rps(p, [0, 2]), [0.145, 0.445])


def test_rps_perfecto_y_peor():
    p = np.array([[1.0, 0.0, 0.0]])
    assert M.rps(p, [0])[0] == 0.0
    assert M.rps(p, [2])[0] == 1.0


def test_log_loss_y_brier():
    p = np.array([[0.5, 0.3, 0.2]])
    assert M.log_loss(p, [0])[0] == pytest.approx(-np.log(0.5))
    assert M.brier(p, [0])[0] == pytest.approx(0.25 + 0.09 + 0.04)
    assert M.brier(np.array([[0.0, 0.0, 1.0]]), [0])[0] == pytest.approx(2.0)


def test_resultado():
    np.testing.assert_array_equal(M.resultado([2, 1, 0], [1, 1, 3]), [0, 1, 2])


def test_bootstrap_reproducible_y_contiene_la_media():
    x = np.random.default_rng(0).random(500)
    a, b = M.bootstrap_ic(x), M.bootstrap_ic(x)
    assert a == b
    media, lo, hi = a
    assert lo < media < hi
    # IC aproximado ≈ media ± 1.96·sd/√n
    se = x.std(ddof=1) / np.sqrt(len(x))
    assert hi - lo == pytest.approx(2 * 1.96 * se, rel=0.1)


def test_bootstrap_diferencia_constante():
    x = np.linspace(0, 1, 100)
    media, lo, hi = M.bootstrap_diferencia(x + 0.1, x)
    assert media == pytest.approx(0.1) and lo == pytest.approx(0.1) and hi == pytest.approx(0.1)


def test_diebold_mariano():
    rng = np.random.default_rng(1)
    a = rng.random(400)
    assert M.diebold_mariano(a, a) == (0.0, 1.0)
    dm, p = M.diebold_mariano(a, a + 0.05 + 0.01 * rng.standard_normal(400))
    assert dm < -5 and p < 1e-6


def test_calibracion_perfecta_en_promedio():
    rng = np.random.default_rng(2)
    p = rng.dirichlet([3, 2, 2], size=20000)
    o = np.array([rng.choice(3, p=fila) for fila in p])
    cal = M.calibracion(p, o)
    assert len(cal) == 30
    assert np.abs(cal["p_media"] - cal["frecuencia"]).max() < 0.05


def test_resumen():
    p = np.array([[0.5, 0.3, 0.2]] * 10)
    r = M.resumen(p, [0] * 10)
    assert r["n"] == 10 and r["rps"] == pytest.approx(0.145)
