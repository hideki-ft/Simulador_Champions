"""Paridad Python → JS con los parámetros reales (PLAN Fase 4, MODELO §3.1-§3.2).

Toma public/data/params_ucl.json tal como lo publica el pipeline y calcula, con el código de
Python (simchamp.modelos.dixon_coles.lambdas y simchamp.modelos.matriz.matriz):
  - λ_L y λ_V de los 36·35 cruces ordenados, en sede propia y en sede neutral;
  - la matriz 11×11 completa de una muestra fija de 60 cruces (semilla 2026).
Lo escribe en motor/tests/fixtures/paridad_params_ucl.json; motor/tests/paridadParamsReales.test.mjs
recalcula lo mismo en JS desde el mismo JSON y exige máx |Δ| < 1e-12.

Fórmulas (MODELO §3.1), con a, d vectores por equipo y c, h, γ escalares:
    log λ_L = c + h·(1 − n) + a_i + d_j + (δ_L(i) − δ_L(j)) + γ·(Elo_i − Elo_j)/100
    log λ_V = c             + a_j + d_i + (δ_L(j) − δ_L(i)) − γ·(Elo_i − Elo_j)/100
Se activan todos los términos (neutral, δ, γ) para que la prueba siga valiendo si el modelo final
cambia; con los valores actuales δ = 0 y γ = 0.
"""

import json
from pathlib import Path

import numpy as np

from simchamp.modelos import dixon_coles as DC
from simchamp.modelos import matriz as MZ

RAIZ = Path(__file__).resolve().parents[2]
PARAMS = RAIZ / "public" / "data" / "params_ucl.json"
SALIDA = RAIZ / "motor" / "tests" / "fixtures" / "paridad_params_ucl.json"


def params_desde_json(p: dict) -> DC.ParamsDC:
    ids = sorted(p["equipos"])
    ligas = sorted(p.get("ligas", {}))
    cfg = DC.ConfigDC(neutral=True, liga=True, elo=True, rho=p.get("rho", 0.0) != 0.0)
    return DC.ParamsDC(
        c=float(p["c"]), h=float(p["h"]), gamma=float(p.get("gamma", 0.0)), rho=float(p.get("rho", 0.0)),
        equipos=ids, a=np.array([p["equipos"][e]["a"] for e in ids], dtype=float),
        d=np.array([p["equipos"][e]["d"] for e in ids], dtype=float),
        ligas=ligas, delta=np.array([p["ligas"][l] for l in ligas], dtype=float), config=cfg,
        liga_de={e: p["equipos"][e]["liga"] for e in ids})


def construir() -> dict:
    p = json.loads(PARAMS.read_text(encoding="utf-8"))
    dc = params_desde_json(p)
    elo = {e: float(v["elo"]) for e, v in p["equipos"].items()}
    ids = sorted(p["equipos"])
    pares = [(i, j) for i in ids for j in ids if i != j]
    local = [i for i, _ in pares] * 2
    visita = [j for _, j in pares] * 2
    neutral = [0.0] * len(pares) + [1.0] * len(pares)
    lam_l, lam_v = DC.lambdas(dc, local, visita, neutral=neutral, elo=elo)
    rng = np.random.default_rng(2026)
    muestra = sorted(int(k) for k in rng.choice(len(local), size=60, replace=False))
    matrices = [dict(k=k, matriz=[float(x) for x in MZ.matriz(lam_l[k], lam_v[k], dc.rho).ravel()])
                for k in muestra]
    return dict(generado_por="pipeline/tests/test_paridad_params_reales.py",
                params=str(PARAMS.relative_to(RAIZ)), fecha_corte=p.get("fecha_corte"),
                local=local, visita=visita, neutral=[int(x) for x in neutral],
                lam_l=[float(x) for x in lam_l], lam_v=[float(x) for x in lam_v],
                rho=dc.rho, matrices=matrices)


def test_fixture_de_paridad_con_params_reales():
    datos = construir()
    assert len(datos["lam_l"]) == 2 * 36 * 35
    assert all(0.0 < x < 10.0 for x in datos["lam_l"] + datos["lam_v"])
    for m in datos["matrices"]:
        assert abs(sum(m["matriz"]) - 1.0) < 1e-14
    texto = json.dumps(datos, indent=None, separators=(",", ":")) + "\n"
    if not SALIDA.exists() or SALIDA.read_text(encoding="utf-8") != texto:
        SALIDA.write_text(texto, encoding="utf-8")
    assert json.loads(SALIDA.read_text(encoding="utf-8")) == datos
