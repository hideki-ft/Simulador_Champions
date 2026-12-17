"""Tests de modelos/en_vivo.py (réplica Python de motor/enVivo.js) y fixture de paridad con el JS.

El fixture motor/tests/fixtures/envivo_paridad.json lo genera este archivo: estados variados →
salida de en_vivo.predecir. motor/tests/enVivo.test.mjs exige la misma salida a 1e-12.
Para regenerarlo tras un cambio deliberado del algoritmo: REGENERAR_FIXTURES=1 pytest -q tests/test_en_vivo.py
"""

import json
import math
import os
from pathlib import Path

import numpy as np
import pytest

from simchamp.modelos import en_vivo as ev

FIXTURE = Path(__file__).resolve().parents[2] / "motor" / "tests" / "fixtures" / "envivo_paridad.json"
SIN_MULT = {"multMarcador": {str(k): 1.0 for k in range(-3, 4)}}

CASOS = [
    dict(estado=dict(minuto=0, gL=0, gV=0), lambda0=[1.45, 1.05], params={}),
    dict(estado=dict(minuto=0, gL=0, gV=0, xgL=0.0, xgV=0.0), lambda0=[1.7, 0.9], params=SIN_MULT),
    dict(estado=dict(minuto=27, gL=1, gV=0, xgL=0.62, xgV=0.15), lambda0=[1.3, 1.3], params={}),
    dict(estado=dict(minuto=45, periodo="DES", gL=1, gV=1, rojasV=1, xgL=0.9, xgV=0.7), lambda0=[1.2, 1.6],
         params={"beta0": 2.5}),
    dict(estado=dict(minuto=47, periodo="1T", gL=0, gV=2, xgL=0.3, xgV=1.4), lambda0=[1.5, 1.0], params={}),
    dict(estado=dict(minuto=61, gL=2, gV=2, rojasL=1, rojasV=1, xgL=1.8, xgV=1.1), lambda0=[1.1, 1.4],
         params={"rojaRival": 1.25, "beta0": 4.0}),
    dict(estado=dict(minuto=88, gL=0, gV=0, xgL=1.2, xgV=0.4, descuento2=8.0), lambda0=[1.3, 1.2], params={}),
    dict(estado=dict(minuto=96, periodo="2T", gL=3, gV=0, xgL=2.5, xgV=0.2), lambda0=[1.9, 0.8], params={}),
    dict(estado=dict(minuto=72, gL=0, gV=1, descuento1=4.0), lambda0=[1.3, 1.2],
         params={"multMarcador": {"-3": 1.23, "-2": 0.93, "-1": 1.2, "0": 1.0, "1": 0.8, "2": 0.96, "3": 0.855}}),
    dict(estado=dict(minuto=90, periodo="FIN", gL=1, gV=2), lambda0=[1.3, 1.2], params={}),
    # configuración publicada si ningún componente pasa la regla de activación: λ_0 fijo (sin xG),
    # sin tabla de marcador y sin rojas, aunque el estado traiga xG y rojas
    dict(estado=dict(minuto=58, gL=1, gV=0, rojasL=1, xgL=1.4, xgV=0.3), lambda0=[1.4, 1.1],
         params={**SIN_MULT, "usarXg": False, "rojaPropia": 1.0, "rojaRival": 1.0, "beta0": 4.0}),
]


def _salida(r: dict) -> dict:
    return dict(pL=r["pL"], pE=r["pE"], pV=r["pV"], golesEsperados=r["golesEsperados"],
                lambdaPost=r["lambdaPost"], tau=r["tau"], tEff=r["tEff"], H=r["H"],
                filas=int(r["matriz"].shape[0]), columnas=int(r["matriz"].shape[1]),
                matriz=[float(x) for x in r["matriz"].ravel()])


def test_minuto_cero_sin_multiplicadores_es_poisson():
    r = ev.predecir(dict(minuto=0, gL=0, gV=0), [1.7, 0.9], SIN_MULT)
    pois = lambda l, k: math.exp(-l) * l ** k / math.factorial(k)
    err = max(abs(r["matriz"][x, y] - pois(1.7, x) * pois(0.9, y)) for x in range(11) for y in range(11))
    assert err < 1e-10
    assert r["matriz"].sum() == pytest.approx(1.0, abs=1e-12)


def test_lote_igual_a_uno_por_uno():
    casos = [c for c in CASOS if "descuento1" not in c["estado"] and "descuento2" not in c["estado"]
             and not c["params"]]
    est = [c["estado"] for c in casos]
    nan = float("nan")
    lote = ev.predecir_lote(
        [e.get("gL", 0) for e in est], [e.get("gV", 0) for e in est],
        [e.get("rojasL", 0) for e in est], [e.get("rojasV", 0) for e in est],
        [e.get("xgL", nan) for e in est], [e.get("xgV", nan) for e in est],
        [e["minuto"] for e in est], [e.get("periodo") or ("1T" if e["minuto"] <= 45 else "2T") for e in est],
        [c["lambda0"][0] for c in casos], [c["lambda0"][1] for c in casos], matriz=True)
    for k, c in enumerate(casos):
        r = ev.predecir(c["estado"], c["lambda0"], c["params"])
        for clave in ("pL", "pE", "pV"):
            assert lote[clave][k] == pytest.approx(r[clave], abs=1e-12)
        assert lote["eL"][k] == pytest.approx(r["golesEsperados"][0], abs=1e-11)
        G = ev.PARAMS_DEFECTO["golesMax"]
        gl0, gv0 = c["estado"].get("gL", 0), c["estado"].get("gV", 0)
        np.testing.assert_allclose(lote["P"][k], r["matriz"][gl0:gl0 + G + 1, gv0:gv0 + G + 1], atol=1e-12)


def test_propiedades_basicas():
    base = ev.predecir(dict(minuto=30, gL=0, gV=0), [1.3, 1.3])
    gol = ev.predecir(dict(minuto=30, gL=1, gV=0), [1.3, 1.3])
    assert gol["pL"] > base["pL"] + 0.1
    fin = ev.predecir(dict(minuto=90, periodo="FIN", gL=0, gV=1), [1.3, 1.3])
    assert (fin["pL"], fin["pE"], fin["pV"]) == (0.0, 0.0, 1.0)
    assert ev.lambda_posterior(1.2, None, 0.4, 3.0) == 1.2
    assert ev.lambda_posterior(1.2, 1.0, 0.4, 3.0) == pytest.approx((3.6 + 1.0) / 3.4)
    assert ev.descuento_segundo(dict(gL=2, gV=0)) == 4.5 + 1.0
    with pytest.raises(ValueError):
        ev.tiempos(dict(minuto=3, periodo="XX"))


def test_usar_xg_falso_ignora_el_xg():
    """usarXg = False deja λ_0 fijo: igual que no tener dato de xG (escalar y lote)."""
    est = dict(minuto=50, gL=0, gV=0, xgL=2.0, xgV=0.2)
    sin = ev.predecir({k: v for k, v in est.items() if not k.startswith("xg")}, [1.2, 1.2])
    apagado = ev.predecir(est, [1.2, 1.2], {"usarXg": False})
    assert apagado["pL"] == pytest.approx(sin["pL"], abs=1e-15) and apagado["lambdaPost"] == [1.2, 1.2]
    lote = ev.predecir_lote([0], [0], [0], [0], [2.0], [0.2], [50], ["2T"], [1.2], [1.2], {"usarXg": False})
    assert lote["pL"][0] == pytest.approx(sin["pL"], abs=1e-12)


def test_fixture_de_paridad_con_js():
    """La salida actual coincide con el fixture que lee motor/tests/enVivo.test.mjs."""
    casos = [dict(c, salida=_salida(ev.predecir(c["estado"], c["lambda0"], c["params"]))) for c in CASOS]
    if os.environ.get("REGENERAR_FIXTURES") == "1" or not FIXTURE.exists():
        FIXTURE.write_text(json.dumps({"descripcion": "generado por pipeline/tests/test_en_vivo.py (paridad 1e-12)",
                                       "casos": casos}, indent=1) + "\n", encoding="utf-8")
    guardado = json.loads(FIXTURE.read_text(encoding="utf-8"))["casos"]
    assert len(guardado) == len(casos)
    for g, c in zip(guardado, casos):
        assert g["estado"] == c["estado"] and g["lambda0"] == c["lambda0"]
        np.testing.assert_allclose(g["salida"]["matriz"], c["salida"]["matriz"], atol=1e-12)
        for clave in ("pL", "pE", "pV", "tau", "tEff", "H"):
            assert g["salida"][clave] == pytest.approx(c["salida"][clave], abs=1e-12)
