"""Fixture de paridad Python → JS de la matriz Dixon-Coles (PLAN Fase 4, MODELO §3.2).

Genera motor/tests/fixtures/matrices_python.json con simchamp.modelos.matriz para varios (λ_L, λ_V, ρ);
motor/tests/dixonColes.test.mjs compara celda a celda la matriz de motor/dixonColes.js (máx |Δ| < 1e-12).
El archivo solo se reescribe si su contenido cambia (es determinista: semilla fija).
"""

import json
from pathlib import Path

import numpy as np

from simchamp.modelos import matriz as MZ

SALIDA = Path(__file__).resolve().parents[2] / "motor" / "tests" / "fixtures" / "matrices_python.json"

# Casos a mano: típicos, λ muy chicos, λ grandes (truncamiento en 10 visible), ρ cerca de sus cotas.
CASOS_FIJOS = [
    (1.6, 1.1, 0.0), (1.3, 0.9, -0.12), (1.2, 1.2, -0.08), (0.05, 0.08, 0.3), (2.9, 0.35, -0.2),
    (6.5, 0.4, 0.0), (0.8, 4.2, 0.1), (3.0, 0.5, -0.08), (1.0, 1.0, -0.99), (0.4, 0.4, 0.99),
    (9.0, 7.5, 0.0), (0.2, 2.5, -0.4 + 1e-6), (2.0, 0.6, 1.0 / (2.0 * 0.6) - 1e-6),
]


def _casos() -> list[tuple[float, float, float]]:
    rng = np.random.default_rng(2026)
    casos = list(CASOS_FIJOS)
    for _ in range(30):
        ll, lv = (float(x) for x in rng.uniform(0.1, 4.0, size=2))
        lo, hi = MZ.cotas_rho(ll, lv)
        rho = float(rng.uniform(float(lo) * 0.95, float(hi) * 0.95))
        casos.append((ll, lv, rho))
    return casos


def construir() -> dict:
    casos = []
    for ll, lv, rho in _casos():
        m = MZ.matriz(ll, lv, rho)
        casos.append(dict(lam_l=ll, lam_v=lv, rho=rho,
                          matriz=[float(v) for v in m.ravel()],
                          p1x2=[float(v) for v in MZ.prob_1x2(m)]))
    return dict(generado_por="pipeline/tests/test_paridad_js.py", algoritmo="simchamp.modelos.matriz",
                max_goles=MZ.MAX_GOLES, casos=casos)


def test_genera_fixture_de_paridad_js():
    datos = construir()
    for c in datos["casos"]:
        m = np.array(c["matriz"]).reshape(11, 11)
        assert abs(m.sum() - 1.0) < 1e-14
        assert (m >= 0).all()
    texto = json.dumps(datos, indent=1) + "\n"
    if not SALIDA.exists() or SALIDA.read_text(encoding="utf-8") != texto:
        SALIDA.write_text(texto, encoding="utf-8")
    assert json.loads(SALIDA.read_text(encoding="utf-8")) == datos
