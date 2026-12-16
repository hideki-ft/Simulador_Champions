"""Orquestador de la Fase 5 y caché de football-data.org (sin red)."""

import json
import os
import time
from datetime import date

from simchamp import actualizar
from simchamp.ingesta import football_data_org


def test_temporada_actual_frontera_julio():
    assert actualizar.temporada_actual(date(2026, 12, 16)) == 2026
    assert actualizar.temporada_actual(date(2027, 6, 30)) == 2026
    assert actualizar.temporada_actual(date(2027, 7, 1)) == 2027
    assert actualizar.etiqueta_temporada(2026) == "2026-27"
    assert actualizar.etiqueta_temporada(2099) == "2099-00"


def test_cada_paso_tiene_funcion():
    for paso in actualizar.PASOS:
        assert callable(getattr(actualizar, f"paso_{paso}"))


def test_resumen_top_y_avisos(tmp_path, monkeypatch):
    d = {"corte": "2026-12-16", "n_torneos": 100, "semilla": 1,
         "equipos": [{"id": f"e{i}", "p_top8": i / 10, "p_campeon": i / 100} for i in range(10)]}
    (tmp_path / "probabilidades_ucl.json").write_text(json.dumps(d), encoding="utf-8")
    monkeypatch.setattr(actualizar, "PUBLIC", tmp_path)
    txt = actualizar.resumen(["football_data_org: «X» (ESP) → x (REVISAR)"])
    filas = [l for l in txt.splitlines() if l.startswith("| e") and not l.startswith("| equipo")]
    assert len(filas) == 8 and filas[0].startswith("| e9 |")
    assert "REVISAR" in txt


class _Resp:
    def __init__(self, n):
        self.text = json.dumps({"n": n})
        self.status_code = 200

    def raise_for_status(self):
        pass

    def json(self):
        return json.loads(self.text)


def test_cliente_refresca_la_copia_vieja(tmp_path, monkeypatch):
    llamadas = []

    def falso_get(url, params=None, headers=None, timeout=None):
        llamadas.append(url)
        return _Resp(len(llamadas))

    monkeypatch.setattr(football_data_org.requests, "get", falso_get)
    monkeypatch.setattr(football_data_org, "PAUSA", 0.0)
    hoy = date(2026, 12, 16)
    c = football_data_org.Cliente(tmp_path, hoy)
    assert c.get("competitions/CL/teams", season=2026) == {"n": 1}
    assert c.get("competitions/CL/teams", season=2026) == {"n": 1}  # caché del día
    archivo = next((tmp_path / hoy.isoformat()).glob("*.json"))
    viejo = time.time() - 2 * 3600
    os.utime(archivo, (viejo, viejo))
    assert football_data_org.Cliente(tmp_path, hoy).get("competitions/CL/teams", season=2026) == {"n": 1}
    c2 = football_data_org.Cliente(tmp_path, hoy, refrescar_horas=1)
    assert c2.get("competitions/CL/teams", season=2026) == {"n": 2}
    assert len(llamadas) == 2
