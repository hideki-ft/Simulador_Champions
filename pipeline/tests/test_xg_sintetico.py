"""Tests de modelos/xg_sintetico.py con datos simulados de coeficientes conocidos."""

import json

import numpy as np
import pandas as pd
import pytest

from simchamp.modelos import xg_sintetico as xs

VERDAD = {"minutos": 0.001, "tiros_puerta": 0.30, "tiros_area": 0.02, "penales": 0.45}


def _simular(n=6000, semilla=7, torneo="mundial_2018"):
    rng = np.random.default_rng(semilla)
    df = pd.DataFrame({
        "torneo": torneo, "match_id": np.arange(n) // 12, "lado": np.where(np.arange(n) % 2 == 0, "L", "V"),
        "tramo": "0-15", "minutos": 15.0 + rng.integers(0, 6, n),
        "tiros_puerta": rng.poisson(1.0, n).astype(float),
        "penales": (rng.random(n) < 0.03).astype(float),
    })
    df["tiros_area"] = df["tiros_puerta"] + rng.poisson(0.8, n)
    mu = sum(VERDAD[c] * df[c] for c in VERDAD)
    df["goles"] = rng.poisson(mu).astype(float)
    df["xg_sb"] = mu
    return df


def test_recupera_coeficientes_conocidos():
    aj = xs.ajustar(_simular(), "identidad")
    assert aj.coef["tiros_puerta"] == pytest.approx(0.30, abs=3 * aj.ee["tiros_puerta"])
    assert aj.coef["penales"] == pytest.approx(0.45, abs=3 * aj.ee["penales"])
    assert all(v >= 0 for v in aj.coef.values())
    assert aj.n_obs == 6000 and aj.covariables == xs.COVARIABLES


def test_enlace_identidad_es_aditivo():
    """xG de los conteos acumulados = suma de los xG de cada tramo (lo que usa el modo en vivo)."""
    df = _simular(n=24)
    coef = VERDAD
    por_tramo = xs.predecir(coef, df).sum()
    acumulado = xs.predecir(coef, df[xs.COVARIABLES].sum().to_frame().T)[0]
    assert acumulado == pytest.approx(por_tramo, rel=1e-12)


def test_enlace_log_usa_minutos_como_exposicion():
    df = pd.DataFrame({"minutos": [15.0, 30.0], "tiros_puerta": [0.0, 0.0], "tiros_area": [0.0, 0.0],
                       "penales": [0.0, 0.0]})
    mu = xs.predecir({"const": np.log(0.01), "tiros_puerta": 0.5, "tiros_area": 0.0, "penales": 0.0}, df, "log")
    assert mu == pytest.approx([0.15, 0.30])


def test_devianza():
    assert xs.devianza([0, 1, 3], [0.0, 1.0, 3.0]) == pytest.approx([0.0, 0.0, 0.0], abs=1e-9)
    d = xs.devianza([0, 2], [0.5, 1.0])
    assert d[0] == pytest.approx(1.0) and d[1] == pytest.approx(2 * (2 * np.log(2) - 1))


def test_validar_y_json_sin_datos_crudos():
    tramos = pd.concat([_simular(3000, 1, "mundial_2018"), _simular(3000, 2, "euro_2020"),
                        _simular(3000, 3, "mundial_2022"), _simular(3000, 4, "euro_2024")], ignore_index=True)
    val = xs.validar(tramos)
    t = val["tabla"].set_index("modelo")
    assert t.loc["GLM identidad", "devianza_tramo"] < t.loc["nulo (tasa × minutos)", "devianza_tramo"]
    prod = xs.ajustar(xs.regular(tramos), "identidad")
    js = xs.a_json(prod, val, hoy="2026-12-17")
    assert js["atribucion"] == "StatsBomb Open Data" and js["version"] and js["fecha"] == "2026-12-17"
    assert set(js["coeficientes"]) == set(xs.COVARIABLES)
    # solo números agregados: ninguna lista de partidos, equipos ni eventos
    texto = json.dumps(js)
    assert "match_id" not in texto and len(texto) < 4000
