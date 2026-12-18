"""Test de humo de la Fase 0: el paquete y sus dependencias importan."""


def test_importa_paquete():
    import simchamp

    assert simchamp.__version__ == "2.0.0"


def test_importa_dependencias():
    import numpy, pandas, scipy, statsmodels, pyarrow  # noqa: F401
