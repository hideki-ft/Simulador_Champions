import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simchamp.modelos import motor_v1 as V1

LEGACY = Path(__file__).resolve().parents[2] / "legacy" / "motor_v1.js"


def test_lambda_glm_igual_al_js_de_referencia():
    # equipo de referencia: ataque 1.0, tiros concedidos 4.0 → λ = mediaXg (× e^0.2 de local)
    lam = V1.lambda_glm(np.array([1.0, 1.0]), np.array([4.0, 4.0]), np.array([True, False]),
                        np.array([False, False]), 1.25)
    np.testing.assert_allclose(lam, [1.25 * np.exp(0.2), 1.25])
    assert V1.lambda_glm(np.array([20.0]), np.array([9.0]), np.array([True]), np.array([False]))[0] == 5.0
    assert V1.lambda_glm(np.array([0.0]), np.array([0.0]), np.array([False]), np.array([True]))[0] == 0.1


def test_dp_conserva_masa_y_simetria():
    P, el, ev = V1.distribucion_90(np.array([1.3, 2.0]), np.array([1.3, 0.7]))
    np.testing.assert_allclose(P.sum(axis=1), 1.0, atol=1e-12)
    p, _, _ = V1.prob_1x2(np.array([1.3]), np.array([1.3]))
    assert p[0, 0] == pytest.approx(p[0, 2], abs=1e-14)


def test_dp_sin_efecto_marcador_es_poisson(monkeypatch):
    # Sin efecto marcador ni truncamiento relevante, dif ~ Skellam(λ_L, λ_V)
    monkeypatch.setattr(V1, "FX_GANA", 0.0)
    monkeypatch.setattr(V1, "FX_PIERDE", 0.0)
    from simchamp.modelos import matriz as MZ
    p, el, ev = V1.prob_1x2(np.array([1.6]), np.array([0.9]))
    ref = MZ.prob_1x2(MZ.matriz(1.6, 0.9, 0.0, max_goles=40))
    np.testing.assert_allclose(p[0], ref, atol=1e-10)
    assert el[0] == pytest.approx(1.6, abs=1e-9) and ev[0] == pytest.approx(0.9, abs=1e-9)


@pytest.mark.skipif(shutil.which("node") is None, reason="sin node")
def test_dp_igual_al_montecarlo_del_v1_en_node():
    """El play90 de legacy/motor_v1.js (Monte Carlo) coincide con la DP exacta."""
    n = 200_000
    codigo = f"""
    const M = require({json.dumps(str(LEGACY))});
    const A = {{tiros_arco: 5.5, conversion: 0.30, tiros_concedidos: 3.6, posesion: 0.5, racha: 0}};
    const B = {{tiros_arco: 4.0, conversion: 0.25, tiros_concedidos: 4.8, posesion: 0.5, racha: 0}};
    const rng = M.crearRNG(12345);
    let l = 0, e = 0, v = 0, gl = 0, gv = 0;
    for (let i = 0; i < {n}; i++) {{
      const r = M.play90(rng, A, B, 1.25, false, 0);
      if (r.gh > r.gv) l++; else if (r.gh === r.gv) e++; else v++;
      gl += r.gh; gv += r.gv;
    }}
    const lamL = M.computeLambdaGlm(A, B, true, false, 1.25), lamV = M.computeLambdaGlm(B, A, false, false, 1.25);
    console.log(JSON.stringify({{l: l/{n}, e: e/{n}, v: v/{n}, gl: gl/{n}, gv: gv/{n}, lamL, lamV}}));
    """
    out = json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout)
    lam_l = V1.lambda_glm(np.array([5.5 * 0.30]), np.array([4.8]), np.array([True]), np.array([False]))
    lam_v = V1.lambda_glm(np.array([4.0 * 0.25]), np.array([3.6]), np.array([False]), np.array([False]))
    assert lam_l[0] == pytest.approx(out["lamL"], rel=1e-14)
    assert lam_v[0] == pytest.approx(out["lamV"], rel=1e-14)
    p, el, ev = V1.prob_1x2(lam_l, lam_v)
    se = np.sqrt(p[0] * (1 - p[0]) / n)
    assert np.all(np.abs(p[0] - [out["l"], out["e"], out["v"]]) < 4 * se)
    assert el[0] == pytest.approx(out["gl"], abs=0.01) and ev[0] == pytest.approx(out["gv"], abs=0.01)


def test_stats_sin_fuga_y_fallback():
    filas = []
    for k in range(15):
        filas.append(dict(id_partido=f"a{k}", fecha=pd.Timestamp("2016-01-01") + pd.Timedelta(days=7 * k),
                          competicion="ENG", local_id="x", visita_id="y", gl90=2, gv90=1,
                          tiros_arco_l=6, tiros_arco_v=3))
    filas.append(dict(id_partido="u", fecha=pd.Timestamp("2016-02-02"), competicion="UCL",
                      local_id="z", visita_id="x", gl90=0, gv90=3, tiros_arco_l=pd.NA, tiros_arco_v=pd.NA))
    df = pd.DataFrame(filas)
    for c in ("gl90", "gv90", "tiros_arco_l", "tiros_arco_v"):
        df[c] = df[c].astype("Int64")  # como en partidos.parquet
    tabla = V1.tabla_equipo_partido(df)
    st = V1.stats_en(tabla, "2016-03-01", ratio=3.0)
    assert st.loc["x", "fuente"] == "liga" and st.loc["x", "gf"] == 2.0 and st.loc["x", "sot_conc"] == 3.0
    assert st.loc["z", "fuente"] == "cualquiera" and st.loc["z", "sot_conc"] == 9.0  # 3 goles × r=3
    assert st.loc["x", "n"] == 9  # solo partidos con fecha < origen
