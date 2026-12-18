"""Tests de ingesta/internacional.py: marcador a 90', categorías de K y parser de openfootball."""

import pandas as pd
import pytest

from simchamp.ingesta import internacional as I

MAPA = {"Mexico": "mex", "South Africa": "rsa", "Czech Republic": "cze", "South Korea": "kor",
        "Germany": "ger", "Paraguay": "par", "Belgium": "bel", "Senegal": "sen"}


@pytest.mark.parametrize("texto, esperado", [
    ("2-0 (1-0)", (2, 0, None, None, None, None)),
    ("0-0", (0, 0, None, None, None, None)),
    ("1-1 a.e.t. (1-1, 0-1), 3-4 pen.", (1, 1, 1, 1, 3, 4)),
    ("3-2 a.e.t. (2-2, 0-1)", (2, 2, 3, 2, None, None)),
    ("1-1 a.e.t (1-1, 1-0), 1-3 pen.", (1, 1, 1, 1, 1, 3)),
])
def test_marcador(texto, esperado):
    d = I.marcador(texto)
    assert tuple(d[k] for k in ("gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v")) == esperado


def test_prorroga_sin_marcador_a_90_falla():
    with pytest.raises(ValueError):
        I.marcador("2-1 a.e.t.")


@pytest.mark.parametrize("torneo, cat", [
    ("FIFA World Cup", "MUN"), ("UEFA Euro", "CONT"), ("Copa América", "CONT"),
    ("FIFA World Cup qualification", "ELIM"), ("African Cup of Nations qualification", "ELIM"),
    ("UEFA Nations League", "ELIM"), ("CFU Caribbean Cup qualification", "OTRO"),
    ("COSAFA Cup", "OTRO"), ("Friendly", "AMI"),
])
def test_categoria(torneo, cat):
    assert I.categoria(torneo) == cat
    assert I.K_CATEGORIA[cat] in (60, 50, 40, 30, 20)


TXT = """= World Cup 2026      # in Canada, USA, and Mexico
# Stadiums:
Group A | Mexico        South Africa    South Korea    Czech Republic
##  ▪ Matchday 1 | Jun 11-17
▪ Matchday 1 | Thu Jun 11

▪ Group A
Thu June 11
  13:00 UTC-6     Mexico  2-0 (1-0)  South Africa        @ Mexico City
               (Julián Quiñones 9' Raúl Jiménez 67')
Wed June 24
  19:00 UTC-6     Czech Republic       0-3 (0-0) Mexico       @ Mexico City
  19:00 UTC-6     South Korea  1-1  South Africa  @ Monterrey (Guadalupe)

▪ Round of 32
Mon Jun 29
  (74) 16:30 UTC-4  Germany 1-1 a.e.t. (1-1, 0-1), 3-4 pen. Paraguay   @ Boston (Foxborough)      ## 1E v 3A
                      (Kai Havertz 54'; Julio Enciso 42')
  (82) 13:00 UTC-7  Belgium 3-2 a.e.t. (2-2, 0-1) Senegal   @ Seattle   ## 1G v 3A/E/H/I/J
"""


def test_parser_openfootball():
    grupos, partidos = I.leer_mundial_txt(TXT, 2026)
    assert grupos == {"A": ["Mexico", "South Africa", "South Korea", "Czech Republic"]}
    assert len(partidos) == 5
    p0, p1, p2, p3, p4 = partidos
    assert (p0["fase"], p0["grupo"], p0["fecha"], p0["pais_sede"]) == ("grupos", "A", pd.Timestamp("2026-06-11"), "MEX")
    assert (p1["local"], p1["visita"], p1["gl90"], p1["gv90"]) == ("Czech Republic", "Mexico", 0, 3)
    assert (p2["gl90"], p2["gv90"], p2["pais_sede"]) == (1, 1, "MEX")
    assert (p3["num"], p3["fase"], p3["pais_sede"], p3["pen_l"], p3["pen_v"]) == (74, "dieciseisavos", "USA", 3, 4)
    assert (p4["gl90"], p4["gv90"], p4["gl120"], p4["gv120"]) == (2, 2, 3, 2)


def test_parser_rondas_en_singular_y_plural():
    """2026 escribe "Quarter-final"/"Semi-final"; 2018/2022, "Quarter-finals"/"Semi-finals"."""
    partido = "  (90) 16:00 UTC-4  Spain 2-1 (1-0)  Argentina  @ Boston (Foxborough)\n"
    for cuartos, semis in (("Quarter-final", "Semi-final"), ("Quarter-finals", "Semi-finals")):
        txt = f"▪ {cuartos}\nFri Jul 10\n{partido}\n▪ {semis}\nTue Jul 14\n{partido}"
        _, partidos = I.leer_mundial_txt(txt, 2026)
        assert [p["fase"] for p in partidos] == ["cuartos", "semis"]


def test_parser_seccion_desconocida_falla():
    with pytest.raises(ValueError, match="desconocida"):
        I.leer_mundial_txt("▪ Round of 64\nMon Jun 29\n", 2026)


def _csvs(tmp_path):
    d = tmp_path / "martj42"
    d.mkdir()
    (d / "results.csv").write_text(
        "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n"
        "2020-01-01,Mexico,South Africa,2,1,Friendly,Mexico City,Mexico,FALSE\n"   # normal
        "2020-02-01,Germany,Paraguay,2,1,UEFA Euro,Munich,Germany,FALSE\n"        # gana en prórroga
        "2020-03-01,Belgium,Senegal,1,1,Copa América,Lima,Peru,TRUE\n"            # penales sin goleadores
        "2020-04-01,Martinique,Mexico,0,0,Gold Cup,Miami,United States,TRUE\n",   # no FIFA
        encoding="utf-8")
    (d / "goalscorers.csv").write_text(
        "date,home_team,away_team,team,scorer,minute,own_goal,penalty,assist\n"
        "2020-02-01,Germany,Paraguay,Germany,A,10,FALSE,FALSE,NA\n"
        "2020-02-01,Germany,Paraguay,Paraguay,B,90,FALSE,FALSE,NA\n"
        "2020-02-01,Germany,Paraguay,Germany,C,105,FALSE,FALSE,NA\n", encoding="utf-8")
    (d / "shootouts.csv").write_text("date,home_team,away_team,winner,first_shooter\n"
                                     "2020-03-01,Belgium,Senegal,Senegal,Belgium\n", encoding="utf-8")
    return d


def test_martj42_marcador_a_90(tmp_path):
    df = I.leer_martj42(_csvs(tmp_path), MAPA).set_index("id_partido")
    a = df.loc["20200101-mex-rsa"]
    assert (a["gl90"], a["gv90"], a["fiable_90"], a["competicion"], a["k_elo"]) == (2, 1, True, "AMI", 20)
    assert pd.isna(a["gl120"]) and not a["neutral"]
    b = df.loc["20200201-ger-par"]  # 2-1 tras prórroga, 1-1 a los 90'
    assert (b["gl90"], b["gv90"], b["gl120"], b["gv120"], b["k_elo"]) == (1, 1, 2, 1, 50)
    c = df.loc["20200301-bel-sen"]
    assert (c["gl90"], c["gv90"], c["ganador_pen"], c["fiable_90"]) == (1, 1, "sen", False)
    d = df.loc["20200401-x-martinique-mex"]
    assert d["local_id"] == "x-martinique" and d["fiable_90"]


def test_mundiales_reales_coinciden_con_martj42():
    if not (I.RAW / "martj42" / "results.csv").exists() or not (I.RAW / "worldcup").exists():
        pytest.skip("sin datos crudos")
    mapa = I.mapa_nombres()
    df, problemas = I.construir()
    assert problemas == []
    w = df[df["fuente"] == "martj42+openfootball"]
    assert w.groupby(w["fecha"].dt.year).size().to_dict() == {2018: 64, 2022: 64, 2026: 104}
    assert df["id_partido"].is_unique
    for anio, n in ((2018, 8), (2022, 8), (2026, 12)):
        grupos, wc = I.leer_mundial(anio, mapa)
        assert len(grupos) == n and all(len(v) == 4 for v in grupos.values())
        locales = wc[~wc["neutral"]]
        assert (locales["pais_sede"].str.lower() == locales["local_id"]).all()
    _, wc26 = I.leer_mundial(2026, mapa)
    assert set(wc26.loc[~wc26["neutral"], "local_id"]) == {"mex", "usa", "can"}
