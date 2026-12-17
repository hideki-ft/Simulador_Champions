"""Clientes de cuotas (The Odds API y OddsPapi) con respuestas SIMULADAS — sin red ni keys."""

import json
from datetime import date

import pytest

from simchamp.ingesta import oddspapi as OP
from simchamp.ingesta import the_odds_api as TOA

EVENTOS = [
    {"id": "ev1", "sport_key": "soccer_uefa_champs_league", "commence_time": "2027-01-20T20:00:00Z",
     "home_team": "Arsenal", "away_team": "Inter Milan",
     "bookmakers": [
         {"key": "pinnacle", "title": "Pinnacle", "last_update": "2027-01-20T19:55:00Z",
          "markets": [{"key": "h2h", "outcomes": [{"name": "Arsenal", "price": 1.9},
                                                  {"name": "Inter Milan", "price": 4.2},
                                                  {"name": "Draw", "price": 3.7}]},
                      {"key": "totals", "outcomes": [{"name": "Over", "price": 1.95, "point": 2.5},
                                                     {"name": "Under", "price": 1.9, "point": 2.5}]}]},
         {"key": "unibet", "title": "Unibet", "markets": [
             {"key": "h2h", "outcomes": [{"name": "Arsenal", "price": 1.8}, {"name": "Inter Milan", "price": 4.0},
                                         {"name": "Draw", "price": 3.6}]}]}]},
    {"id": "ev2", "commence_time": "2027-01-21T17:45:00Z", "home_team": "Sabah FK", "away_team": "Galatasaray",
     "bookmakers": [
         {"key": "a", "markets": [{"key": "h2h", "outcomes": [{"name": "Sabah FK", "price": 5.0},
                                                              {"name": "Galatasaray", "price": 1.6},
                                                              {"name": "Draw", "price": 4.0}]}]},
         {"key": "b", "markets": [{"key": "h2h", "outcomes": [{"name": "Sabah FK", "price": 6.0},
                                                              {"name": "Galatasaray", "price": 1.5},
                                                              {"name": "Draw", "price": 4.4}]},
                                  {"key": "totals", "outcomes": [{"name": "Over", "price": 1.7, "point": 2.5},
                                                                 {"name": "Under", "price": 2.2, "point": 2.5},
                                                                 {"name": "Over", "price": 3.1, "point": 3.5}]}]}]},
]


class _Resp:
    def __init__(self, datos, headers=None):
        self.text = json.dumps(datos)
        self._d = datos
        self.headers = headers or {}

    def json(self):
        return self._d

    def raise_for_status(self):
        pass


def test_the_odds_api_parsea_pinnacle_o_promedio():
    df = TOA.parsear(EVENTOS)
    a, s = df.iloc[0], df.iloc[1]
    assert (a.casa_cuota, a.cuota_l, a.cuota_e, a.cuota_v, a.cuota_over25) == ("pinnacle", 1.9, 3.7, 4.2, 1.95)
    assert s.casa_cuota == "promedio" and s.cuota_l == pytest.approx(5.5) and s.cuota_v == pytest.approx(1.55)
    assert s.cuota_over25 == 1.7 and s.cuota_under25 == 2.2  # solo la línea 2.5
    assert str(a.fecha.date()) == "2027-01-20"


def test_the_odds_api_cache_no_repite_y_no_guarda_la_key(tmp_path, monkeypatch):
    llamadas = []

    def falso_get(url, params=None, timeout=None):
        llamadas.append((url, dict(params)))
        return _Resp(EVENTOS, {"x-requests-used": "2", "x-requests-remaining": "498"})

    monkeypatch.setattr(TOA.requests, "get", falso_get)
    c = TOA.Cliente(tmp_path, hoy=date(2027, 1, 19), key="SECRETA123")
    assert c.cuotas() == EVENTOS and c.cuotas() == EVENTOS
    assert len(llamadas) == 1 and llamadas[0][1]["apiKey"] == "SECRETA123"
    for f in tmp_path.rglob("*"):
        assert "SECRETA123" not in f.name and (f.is_dir() or "SECRETA123" not in f.read_text())
    assert json.loads((tmp_path / "uso_2027-01.json").read_text())["creditos"] == 2


def test_the_odds_api_sin_key_falla_claro(tmp_path):
    with pytest.raises(RuntimeError, match="ODDS_API_KEY"):
        TOA.Cliente(tmp_path, key="").cuotas()


def test_the_odds_api_respeta_presupuesto(tmp_path, monkeypatch):
    (tmp_path / "uso_2027-01.json").write_text(json.dumps({"creditos": 499, "llamadas": 200}))
    monkeypatch.setattr(TOA.requests, "get", lambda *a, **k: pytest.fail("no debía llamar"))
    with pytest.raises(RuntimeError, match="Presupuesto"):
        TOA.Cliente(tmp_path, hoy=date(2027, 1, 19), key="k").cuotas()


HIST = {"fixtureId": "fx1", "bookmakers": {"pinnacle": {"markets": {
    "101": {"outcomes": {
        "101": {"players": {"0": [{"createdAt": "2025-09-15T10:00:00Z", "price": 4.5},
                                  {"createdAt": "2025-09-16T16:40:00Z", "price": 4.1},
                                  {"createdAt": "2025-09-16T17:30:00Z", "price": 9.0}]}},
        "102": {"players": {"0": [{"createdAt": "2025-09-16T16:30:00Z", "price": 3.6}]}},
        "103": {"players": {"0": [{"createdAt": "2025-09-16T16:30:00Z", "price": 1.95}]}}}},
    "1010": {"outcomes": {"1010": {"players": {"0": [{"createdAt": "2025-09-16T16:30:00Z", "price": 2.05}]}},
                          "1011": {"players": {"0": [{"createdAt": "2025-09-16T16:30:00Z", "price": 1.8}]}}}}}}}}


def test_oddspapi_cierre_es_el_ultimo_precio_antes_del_inicio():
    o = OP.parsear_cuotas(HIST, "2025-09-16T16:45:00Z")
    assert (o["cuota_l"], o["cuota_e"], o["cuota_v"]) == (4.1, 3.6, 1.95)  # el 9.0 es en vivo: no cuenta
    assert (o["cuota_over25"], o["cuota_under25"], o["casa_cuota"]) == (2.05, 1.8, "pinnacle")


def test_oddspapi_cache_permanente_y_presupuesto(tmp_path, monkeypatch):
    llamadas = []
    fx = [{"fixtureId": "fx1", "startTime": "2025-09-16T16:45:00Z", "participant1Name": "Athletic Club",
           "participant2Name": "Arsenal"}]

    def falso_get(url, params=None, timeout=None):
        llamadas.append(url)
        return _Resp(fx if url.endswith("fixtures") else HIST)

    monkeypatch.setattr(OP.requests, "get", falso_get)
    c = OP.Cliente(tmp_path, hoy=date(2026, 12, 17), key="CLAVE")
    df = OP.cuotas_torneo(c, "t1", "2025-09-16", "2025-09-17")
    df2 = OP.cuotas_torneo(OP.Cliente(tmp_path, hoy=date(2027, 3, 1), key="CLAVE"), "t1", "2025-09-16", "2025-09-17")
    assert len(llamadas) == 2 and df.equals(df2)  # la segunda vez (otro mes) sale todo de la caché
    assert df.iloc[0].cuota_l == 4.1 and df.iloc[0].local == "Athletic Club"
    assert json.loads((tmp_path / "uso_2026-12.json").read_text())["llamadas"] == 2
    (tmp_path / "uso_2026-12.json").write_text(json.dumps({"llamadas": 250}))
    with pytest.raises(RuntimeError, match="Presupuesto"):
        c.cuotas_historicas("otro")
