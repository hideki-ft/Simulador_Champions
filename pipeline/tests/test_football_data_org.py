"""Tests de ingesta/football_data_org.py con respuestas reales recortadas (UCL 2025-26)."""

from simchamp.ingesta.football_data_org import _goles, pais, parsear

TEMP = {"startDate": "2025-09-16"}


def _m(id_, fecha, stage, status, h, a, score, matchday=None):
    return {"id": id_, "utcDate": fecha, "stage": stage, "status": status, "matchday": matchday,
            "season": TEMP, "homeTeam": {"id": h, "name": f"E{h}", "tla": f"T{h}"},
            "awayTeam": {"id": a, "name": f"E{a}", "tla": f"T{a}"}, "score": score}


REG = {"duration": "REGULAR", "fullTime": {"home": 2, "away": 3}, "halfTime": {"home": 1, "away": 3}}
# Final 2025-26 tal como la devuelve la API
FINAL = {"winner": "HOME_TEAM", "duration": "PENALTY_SHOOTOUT", "fullTime": {"home": 5, "away": 4},
         "halfTime": {"home": 0, "away": 1}, "regularTime": {"home": 1, "away": 1},
         "extraTime": {"home": 0, "away": 0}, "penalties": {"home": 4, "away": 3}}
# Juventus–Galatasaray, playoff 2025-26
PRORROGA = {"duration": "EXTRA_TIME", "fullTime": {"home": 3, "away": 2},
            "regularTime": {"home": 3, "away": 0}, "extraTime": {"home": 0, "away": 2}}

EQUIPOS = {"teams": [{"id": 1, "area": {"code": "DEU"}}, {"id": 2, "area": {"code": "ENG"}},
                     {"id": 3, "area": {"code": "ITA"}}, {"id": 4, "area": {"code": "TUR"}}]}


def test_goles_regular_prorroga_y_penales():
    assert _goles(REG) == dict(gl90=2, gv90=3, gl120=None, gv120=None, pen_l=None, pen_v=None)
    assert _goles(PRORROGA) == dict(gl90=3, gv90=0, gl120=3, gv120=2, pen_l=None, pen_v=None)
    assert _goles(FINAL) == dict(gl90=1, gv90=1, gl120=1, gv120=1, pen_l=4, pen_v=3)


def test_pais_iso_a_codigo_openfootball():
    assert (pais("DEU"), pais("NLD"), pais("ENG"), pais("POR")) == ("GER", "NED", "ENG", "POR")


def test_parsear_fases_piernas_y_pendientes():
    pj = {"matches": [
        _m(10, "2025-09-16T16:45:00Z", "LEAGUE_STAGE", "FINISHED", 1, 2, REG, matchday=1),
        _m(11, "2026-02-17T20:00:00Z", "PLAYOFFS", "FINISHED", 4, 3, REG),
        _m(12, "2026-02-25T20:00:00Z", "PLAYOFFS", "FINISHED", 3, 4, PRORROGA),
        _m(13, "2026-05-30T16:00:00Z", "FINAL", "FINISHED", 1, 2, FINAL),
        _m(14, "2027-01-20T20:00:00Z", "LEAGUE_STAGE", "TIMED", 2, 3,
           {"duration": "REGULAR", "fullTime": {"home": None, "away": None}}, matchday=7),
    ]}
    df = parsear(pj, EQUIPOS)
    assert list(df["fase"]) == ["liga", "playoff", "playoff", "final", "liga"]
    assert list(df["pierna"]) == [0, 1, 2, 0, 0]
    assert df.iloc[0]["temporada"] == "2025-26" and df.iloc[0]["pais_local"] == "GER"
    assert df.iloc[0]["jornada"] == 1 and df.iloc[0]["hora"] == "16:45"
    assert bool(df.iloc[3]["neutral"]) and not bool(df.iloc[2]["neutral"])
    assert (df.iloc[2]["gl90"], df.iloc[2]["gl120"], df.iloc[2]["gv120"]) == (3, 3, 2)
    assert df.iloc[4]["estado"] == "pendiente" and df["gl90"].isna().iloc[4]
