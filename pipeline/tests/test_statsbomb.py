"""Tests de ingesta/statsbomb.py con un partido inventado a mano (no se copia JSON de StatsBomb).

Partido ficticio "A" (local) vs "B" (visita), con prórroga y tanda:
    1T: 22' penal gol de A · 35' gol de A · 40' tiro de B fuera del área desviado ·
        46' (descuento) tiro de B en el área atajado · fin del 1T en 47:30
    2T: 60' amarilla a B · 70' segunda amarilla a A (roja) · 80' penal gol de B ·
        81' autogol de A (gol de B) · 92' (descuento) tiro de B al palo y atajado, fuera del
        área · fin del 2T en 96:00 → 90' = 2-2
    Prórroga: 108' gol de A · 117' penal gol de B → 120' = 3-3 (fines en 106:00 y 122:00)
    Tanda: A 2 de 3, B 1 de 3
"""

import gzip
import json

import pytest

from simchamp.ingesta import statsbomb as sb


def _ev(tipo, periodo, minuto, segundo=0, equipo="A", **extra):
    return {"type": {"name": tipo}, "period": periodo, "minute": minuto, "second": segundo,
            "team": {"name": equipo}, **extra}


def _tiro(periodo, minuto, equipo, outcome, loc, xg, tipo="Open Play", segundo=0):
    return _ev("Shot", periodo, minuto, segundo, equipo, location=loc,
               shot={"outcome": {"name": outcome}, "type": {"name": tipo}, "statsbomb_xg": xg})


PENAL = [108.0, 40.0]
META = {"match_id": 7, "match_date": "2022-12-18", "kick_off": "16:00:00.000",
        "competition_stage": {"name": "Final"}, "home_team": {"home_team_name": "Argentina"},
        "away_team": {"away_team_name": "France"}, "home_score": 3, "away_score": 3}


def _eventos(a="Argentina", b="France"):
    return [
        _ev("Half Start", 1, 0, 0, a), _ev("Half Start", 1, 0, 0, b),
        _tiro(1, 22, a, "Goal", PENAL, 0.78, tipo="Penalty"),
        _tiro(1, 35, a, "Goal", [110.0, 30.0], 0.30),
        _tiro(1, 40, b, "Off T", [90.0, 40.0], 0.03),
        _tiro(1, 46, b, "Saved", [105.0, 45.0], 0.10),
        _ev("Half End", 1, 47, 30, a), _ev("Half End", 1, 47, 30, b),
        _ev("Foul Committed", 2, 60, 0, b, foul_committed={"card": {"name": "Yellow Card"}}),
        _ev("Bad Behaviour", 2, 70, 0, a, bad_behaviour={"card": {"name": "Second Yellow"}}),
        _tiro(2, 80, b, "Goal", PENAL, 0.78, tipo="Penalty"),
        _ev("Own Goal Against", 2, 81, 5, a), _ev("Own Goal For", 2, 81, 5, b),
        _tiro(2, 92, b, "Saved to Post", [100.0, 40.0], 0.05),
        _ev("Half End", 2, 96, 0, a), _ev("Half End", 2, 96, 0, b),
        _tiro(3, 108, a, "Goal", [115.0, 38.0], 0.50),
        _ev("Half End", 3, 106, 0, a),
        _tiro(4, 117, b, "Goal", PENAL, 0.78, tipo="Penalty"),
        _ev("Half End", 4, 122, 0, a),
        _tiro(5, 125, a, "Goal", PENAL, 0.78, tipo="Penalty"),
        _tiro(5, 125, b, "Saved", PENAL, 0.78, tipo="Penalty"),
        _tiro(5, 126, a, "Goal", PENAL, 0.78, tipo="Penalty"),
        _tiro(5, 126, b, "Goal", PENAL, 0.78, tipo="Penalty"),
        _tiro(5, 127, a, "Off T", PENAL, 0.78, tipo="Penalty"),
        _tiro(5, 127, b, "Off T", PENAL, 0.78, tipo="Penalty"),
    ]


@pytest.fixture(scope="module")
def resumen():
    return sb.resumir_partido(META, _eventos(), "mundial_2022")


def test_tramo_reloj_con_descuentos():
    assert sb.tramo(1, 0) == "0-15" and sb.tramo(1, 14) == "0-15" and sb.tramo(1, 15) == "15-30"
    assert sb.tramo(1, 46) == "30-45"          # descuento del 1T
    assert sb.tramo(2, 45) == "45-60" and sb.tramo(2, 75) == "75-90"
    assert sb.tramo(2, 93) == "75-90"          # descuento del 2T
    assert sb.tramo(3, 100) == "prorroga" and sb.tramo(4, 118) == "prorroga"


def test_area_borde_incluido():
    assert sb._en_area([102.0, 18.0]) and sb._en_area([120.0, 62.0])
    assert not sb._en_area([101.9, 40.0]) and not sb._en_area([110.0, 17.9]) and not sb._en_area(None)


def test_partido_marcadores_rojas_y_descuentos(resumen):
    p, _, _ = resumen
    assert (p["gl90"], p["gv90"]) == (2, 2)              # el autogol de A cuenta para B
    assert (p["gl120"], p["gv120"]) == (3, 3)
    assert (p["pen_l"], p["pen_v"]) == (2, 1)            # la tanda va aparte
    assert (p["rojas_l"], p["rojas_v"]) == (1, 0)        # segunda amarilla = roja; amarilla no
    assert p["descuento_1t"] == pytest.approx(2.5) and p["descuento_2t"] == pytest.approx(6.0)
    assert p["prorroga"] and p["tanda"] and p["fase"] == "final"
    assert (p["codigo_local"], p["codigo_visita"]) == ("arg", "fra")
    assert p["xg_sb_l"] == pytest.approx(1.08) and p["xg_sb_v"] == pytest.approx(0.96)


def test_tramos_conteos(resumen):
    _, tramos, _ = resumen
    t = {(f["lado"], f["tramo"]): f for f in tramos}
    a = t[("L", "15-30")]
    assert (a["goles"], a["goles_penal"], a["tiros"], a["tiros_puerta"], a["tiros_area"], a["penales"]) == (1, 1, 1, 1, 1, 1)
    b = t[("V", "30-45")]                                 # incluye el tiro del descuento (46')
    assert (b["tiros"], b["tiros_puerta"], b["tiros_area"], b["goles"]) == (2, 1, 1, 0)
    assert b["minutos"] == pytest.approx(17.5) and b["xg_sb"] == pytest.approx(0.13)
    b = t[("V", "75-90")]                                 # penal + autogol a favor + tiro al palo
    assert (b["goles"], b["goles_penal"], b["tiros"], b["tiros_puerta"], b["tiros_area"], b["penales"]) == (2, 1, 2, 2, 1, 1)
    assert b["minutos"] == pytest.approx(21.0)
    assert t[("L", "60-75")]["rojas"] == 1 and t[("V", "60-75")]["rojas"] == 0
    assert t[("L", "prorroga")]["goles"] == 1 and t[("V", "prorroga")]["goles_penal"] == 1
    assert t[("L", "prorroga")]["minutos"] == pytest.approx(33.0)
    # la tanda (periodo 5) no entra en ningún tramo
    assert sum(f["penales"] for f in tramos) == 3 and sum(f["goles"] for f in tramos) == 6
    assert len(tramos) == 14


def test_minutos_acumulados(resumen):
    _, _, minutos = resumen
    m = {(f["periodo"], f["minuto"]): f for f in minutos}
    assert m[(1, 21)]["goles_l"] == 0 and m[(1, 22)]["goles_l"] == 1
    assert max(k[1] for k in m if k[0] == 1) == 47      # fin del 1T en 47:30
    assert min(k[1] for k in m if k[0] == 2) == 45 and max(k[1] for k in m if k[0] == 2) == 95
    f = m[(2, 89)]                                       # estado al reloj 90:00
    assert (f["goles_l"], f["goles_v"], f["rojas_l"], f["penales_v"]) == (2, 2, 1, 1)
    assert f["tiros_puerta_v"] == 2 and m[(2, 92)]["tiros_puerta_v"] == 3
    assert m[(4, 121)]["goles_l"] == 3 and m[(4, 121)]["goles_v"] == 3   # sin la tanda


def test_verificar_contra_marcador_oficial(resumen):
    import pandas as pd
    p, _, _ = resumen
    df = pd.DataFrame([p])
    for c in ["gl120", "gv120", "pen_l", "pen_v"]:
        df[c] = df[c].astype("Int64")
    assert sb.verificar(df) == []
    df.loc[0, "gl_sb"] = 4
    assert len(sb.verificar(df)) == 1


def test_partido_sin_prorroga_ni_half_end():
    evs = [_tiro(1, 10, "Peru", "Goal", [110.0, 40.0], 0.4), _tiro(2, 70, "Denmark", "Blocked", [95.0, 40.0], 0.02)]
    meta = dict(META, home_team={"home_team_name": "Peru"}, away_team={"away_team_name": "Denmark"},
                home_score=1, away_score=0)
    p, tramos, minutos = sb.resumir_partido(meta, evs, "mundial_2018")
    assert (p["gl90"], p["gv90"], p["gl120"], p["pen_l"]) == (1, 0, None, None)
    assert p["descuento_1t"] == 0.0 and p["descuento_2t"] == 0.0   # sin "Half End": fin teórico
    assert len(tramos) == 12 and {f["periodo"] for f in minutos} == {1, 2}


def test_buscar_torneos():
    comps = [{"competition_id": 43, "season_id": 3, "competition_name": "FIFA World Cup",
              "season_name": "2018", "competition_gender": "male"},
             {"competition_id": 53, "season_id": 106, "competition_name": "UEFA Women's Euro",
              "season_name": "2022", "competition_gender": "female"}]
    assert sb.buscar_torneos(comps, ("mundial_2018",)) == {"mundial_2018": (43, 3)}
    with pytest.raises(ValueError):
        sb.buscar_torneos(comps, ("euro_2024",))


def test_cliente_usa_cache_sin_red(tmp_path, monkeypatch):
    ruta = tmp_path / "matches" / "1" / "2.json.gz"
    ruta.parent.mkdir(parents=True)
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        json.dump([{"match_id": 1}], f)

    def sin_red(*a, **k):
        raise AssertionError("no debía llamar a la red")

    cli = sb.Cliente(tmp_path)
    monkeypatch.setattr(cli._sesion, "get", sin_red)
    assert cli.get("matches/1/2.json") == [{"match_id": 1}]


def test_codigos_fifa_trigramas():
    assert len(sb.CODIGOS_FIFA) == 54
    assert all(len(c) == 3 and c.islower() for c in sb.CODIGOS_FIFA.values())
    assert len(set(sb.CODIGOS_FIFA.values())) == 54
