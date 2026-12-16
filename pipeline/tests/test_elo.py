"""Tests de propiedades del Elo (MODELO §2)."""

import math

import numpy as np
import pandas as pd
import pytest

from simchamp.ratings.elo import ParamsElo, calcular, delta, elo_en, esperado

P = ParamsElo()


def _partidos(filas):
    cols = ["fecha", "temporada", "competicion", "local_id", "visita_id", "gl90", "gv90", "neutral"]
    df = pd.DataFrame(filas, columns=cols)
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["estado"] = "jugado"
    return df


def test_esperado_iguales_neutral_es_medio():
    assert esperado(1500, 1500, True, P) == pytest.approx(0.5)


def test_esperado_con_localia():
    # +70 de localía con s = 400: 1/(1+10^(-70/400))
    assert esperado(1500, 1500, False, P) == pytest.approx(1 / (1 + 10 ** (-70 / 400)))


def test_neutral_hfa_no_participa():
    # En sede neutral, invertir local/visita da el cambio exactamente opuesto.
    d1 = delta(1600, 1450, 2, 1, True, 20, P)
    d2 = delta(1450, 1600, 1, 2, True, 20, P)
    assert d1 == pytest.approx(-d2)
    # Con localía no es simétrico.
    assert delta(1600, 1450, 2, 1, False, 20, P) != pytest.approx(-delta(1450, 1600, 1, 2, False, 20, P))


def test_factor_g():
    # G = sqrt(max(1, |Δg|)): 1-0 y 0-0 usan G = 1; 3-0 usa sqrt(3).
    e = esperado(1500, 1500, True, P)
    assert delta(1500, 1500, 1, 0, True, 20, P) == pytest.approx(20 * 1 * (1 - e))
    assert delta(1500, 1500, 3, 0, True, 20, P) == pytest.approx(20 * math.sqrt(3) * (1 - e))
    assert delta(1500, 1500, 0, 0, True, 20, P) == pytest.approx(0.0)


def test_suma_cero_por_partido_y_total():
    rng = np.random.default_rng(2026)
    equipos = [f"E{i}" for i in range(8)]
    filas = []
    for d in range(200):
        i, j = rng.choice(8, 2, replace=False)
        filas.append((pd.Timestamp("2015-09-01") + pd.Timedelta(days=d), "2015-16", "ENG",
                      equipos[i], equipos[j], int(rng.poisson(1.5)), int(rng.poisson(1.1)),
                      bool(rng.random() < 0.1)))
    hist, est = calcular(_partidos(filas), p=P)
    cambio = hist["elo_post"] - hist["elo_pre"]
    por_partido = cambio.values.reshape(-1, 2).sum(axis=1)
    assert np.allclose(por_partido, 0.0)
    assert sum(est.r.values()) == pytest.approx(8 * P.r_inicial)


def test_regresion_entre_temporadas():
    f = [
        ("2015-09-01", "2015-16", "ENG", "A", "B", 3, 0, False),
        ("2016-09-01", "2016-17", "ENG", "A", "B", 0, 0, False),
    ]
    hist, _ = calcular(_partidos(f), p=P)
    r_a = hist.iloc[0]["elo_post"]
    r_b = hist.iloc[1]["elo_post"]
    media = (r_a + r_b) / 2
    pre_a = hist[(hist.equipo == "A") & (hist.competicion == "ENG")].iloc[1]["elo_pre"]
    assert pre_a == pytest.approx(0.8 * r_a + 0.2 * media)
    # elo_en incluye la regresión (fila 'REGRESION' el día antes) y no ve el partido del día
    assert elo_en(hist, "2016-09-01")["A"] == pytest.approx(pre_a)
    assert elo_en(hist, "2015-09-01") == {}


def test_recien_llegado_hereda_media_de_descendidos_y_tope():
    f = [
        ("2015-09-01", "2015-16", "ENG", "A", "B", 0, 4, False),
        ("2015-09-08", "2015-16", "ENG", "B", "A", 2, 0, False),
        ("2016-09-01", "2016-17", "ENG", "B", "C", 1, 1, False),  # A desciende, C sube
    ]
    hist, _ = calcular(_partidos(f), p=ParamsElo(min_partidos_intl=0))
    # elo de A tras la regresión (el día antes de la temporada 2016-17)
    reg = hist[(hist.competicion == "REGRESION") & (hist.equipo == "A")]["elo_post"].iloc[0]
    pre_c = hist[(hist.equipo == "C")]["elo_pre"].iloc[0]
    assert pre_c == pytest.approx(reg)
    # Con la regla de liga chica (0 partidos internacionales < 30) se aplica el tope 1400.
    hist2, _ = calcular(_partidos(f), p=P)
    assert hist2[hist2.equipo == "C"]["elo_pre"].iloc[0] == pytest.approx(min(reg, 1400.0))


def test_k_uefa_y_partidos_no_jugados():
    f = [("2015-09-15", "2015-16", "UCL", "A", "B", 1, 0, False),
         ("2015-09-16", "2015-16", "UCL", "C", "D", 3, 0, False)]
    df = _partidos(f)
    df.loc[1, "estado"] = "adjudicado"
    hist, est = calcular(df, p=ParamsElo(r_inicial=1500))
    assert set(est.r) == {"A", "B"}
    assert hist.iloc[0]["elo_post"] - 1500 == pytest.approx(P.k_uefa * (1 - esperado(1500, 1500, False, P)))


def test_ligas_de_anio_calendario_no_disparan_regresiones_extra():
    # ENG ('2016-17') y NOR ('2016') intercalados: una sola regresión, el 1-jul-2017.
    f = [
        ("2016-08-20", "2016-17", "ENG", "A", "B", 2, 0, False),
        ("2016-09-10", "2016", "NOR", "C", "D", 1, 0, False),
        ("2016-10-01", "2016-17", "ENG", "B", "A", 1, 1, False),
        ("2017-04-01", "2017", "NOR", "D", "C", 0, 0, False),
        ("2017-04-08", "2016-17", "ENG", "A", "B", 0, 1, False),
        ("2017-08-12", "2017-18", "ENG", "A", "B", 1, 0, False),
    ]
    hist, _ = calcular(_partidos(f), p=P)
    reg = hist[hist.competicion == "REGRESION"]
    assert reg["fecha"].nunique() == 1
    assert reg["fecha"].iloc[0] == pd.Timestamp("2017-08-11")
