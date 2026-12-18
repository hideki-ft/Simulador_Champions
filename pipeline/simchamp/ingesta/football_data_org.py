"""Ingesta de football-data.org v4 (plan gratis) — PLAN Fase 1, MODELO §9.

Calendario y resultados de la CL 2026-27 (y temporadas pasadas para validar contra
openfootball). Límite del plan gratis: 10 req/min → una llamada cada ≥ 6.5 s. Las
respuestas se guardan en data/raw/football_data_org/AAAA-MM-DD/ y no se repiten en el día.

La key va en el encabezado X-Auth-Token. Local: FOOTBALL_DATA_ORG_KEY en .env. En la nube
la inyecta el proxy (el código no la necesita ni la ve). Plan gratis: uso no comercial.

Marcador (verificado con la UCL 2025-26): `fullTime` INCLUYE prórroga y tanda
(final PSG–Arsenal: fullTime 5-4 = regularTime 1-1 + extraTime 0-0 + penalties 4-3).
Por eso gl90 = regularTime cuando existe (CLAUDE.md regla 9).
"""

from __future__ import annotations

import json
import os
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from simchamp.ingesta.openfootball import COLUMNAS as COLUMNAS_OF, _asignar_piernas

URL = "https://api.football-data.org/v4"
PAUSA = 6.5  # s entre llamadas (10 req/min)

FASES = {
    "LEAGUE_STAGE": "liga", "GROUP_STAGE": "liga", "PLAYOFFS": "playoff",
    "LAST_16": "octavos", "QUARTER_FINALS": "cuartos", "SEMI_FINALS": "semis", "FINAL": "final",
}
ESTADOS = {
    "FINISHED": "jugado", "AWARDED": "adjudicado", "CANCELLED": "cancelado",
    "SCHEDULED": "pendiente", "TIMED": "pendiente", "POSTPONED": "pendiente",
    "SUSPENDED": "pendiente", "IN_PLAY": "en_juego", "PAUSED": "en_juego",
}
COMPETICIONES = {"CL": "UCL"}
# Códigos de área de football-data.org que difieren de los de openfootball / equipos.csv
_PAISES = {"DEU": "GER", "GRC": "GRE", "NLD": "NED", "CHE": "SUI", "DNK": "DEN", "HRV": "CRO",
           "PRT": "POR", "BGR": "BUL", "SVN": "SVN", "ROM": "ROU"}

COLUMNAS = COLUMNAS_OF + ["id_fuente", "tla_local", "tla_visita"]


class Cliente:
    """GET con caché diaria y pausa para respetar 10 req/min.

    refrescar_horas: si la copia del día tiene más de esas horas se vuelve a pedir (el workflow
    corre 4 veces al día y la caché de Actions trae la copia de la corrida anterior).
    """

    def __init__(self, dir_cache: Path, hoy: date | None = None, refrescar_horas: float | None = None):
        self.dir = dir_cache / (hoy or date.today()).isoformat()
        self.refrescar_horas = refrescar_horas
        self._ultima = 0.0
        key = os.getenv("FOOTBALL_DATA_ORG_KEY")
        self.headers = {"X-Auth-Token": key} if key else {}

    def get(self, ruta: str, **params) -> dict:
        nombre = ruta.strip("/").replace("/", "_") + "".join(f"_{k}-{v}" for k, v in sorted(params.items()))
        archivo = self.dir / f"{nombre}.json"
        if archivo.exists() and (self.refrescar_horas is None
                                 or time.time() - archivo.stat().st_mtime < self.refrescar_horas * 3600):
            return json.loads(archivo.read_text(encoding="utf-8"))
        espera = PAUSA - (time.monotonic() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        r = requests.get(f"{URL}/{ruta.strip('/')}", params=params, headers=self.headers, timeout=30)
        self._ultima = time.monotonic()
        r.raise_for_status()
        self.dir.mkdir(parents=True, exist_ok=True)
        archivo.write_text(r.text, encoding="utf-8")
        return r.json()


def pais(codigo_area: str) -> str:
    return _PAISES.get(codigo_area, codigo_area)


def _goles(score: dict) -> dict:
    """score de la API → gl90..pen_v. Ver docstring del módulo."""
    dur = score.get("duration")
    ft, rt = score.get("fullTime") or {}, score.get("regularTime")
    if dur == "REGULAR" or rt is None:
        return dict(gl90=ft.get("home"), gv90=ft.get("away"),
                    gl120=None, gv120=None, pen_l=None, pen_v=None)
    et = score.get("extraTime") or {"home": 0, "away": 0}
    pen = score.get("penalties") or {}
    return dict(gl90=rt["home"], gv90=rt["away"],
                gl120=rt["home"] + et["home"], gv120=rt["away"] + et["away"],
                pen_l=pen.get("home"), pen_v=pen.get("away"))


def parsear(partidos_json: dict, equipos_json: dict, competicion: str = "UCL") -> pd.DataFrame:
    """Respuestas de /competitions/{c}/matches y /teams → DataFrame (esquema de openfootball
    + id_fuente y TLA). La temporada sale de season.startDate."""
    paises = {t["id"]: pais(t["area"]["code"]) for t in equipos_json["teams"]}
    filas = []
    for m in partidos_json["matches"]:
        ini = date.fromisoformat(m["season"]["startDate"]).year
        fase = FASES[m["stage"]]
        h, a = m["homeTeam"], m["awayTeam"]
        utc = pd.Timestamp(m["utcDate"])
        filas.append(dict(
            fecha=pd.Timestamp(utc.date()), hora=utc.strftime("%H:%M"),
            competicion=competicion, temporada=f"{ini}-{str(ini + 1)[-2:]}",
            fase=fase, fase_original=m["stage"], jornada=m.get("matchday") if fase == "liga" else None,
            local=h["name"], pais_local=paises.get(h["id"]), visita=a["name"], pais_visita=paises.get(a["id"]),
            **_goles(m["score"]), estado=ESTADOS[m["status"]], neutral=fase == "final",
            id_fuente=m["id"], tla_local=h.get("tla"), tla_visita=a.get("tla"),
        ))
    _asignar_piernas(filas)
    df = pd.DataFrame(filas, columns=COLUMNAS)
    for c in ["gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v", "jornada"]:
        df[c] = df[c].astype("Int64")
    return df.sort_values(["fecha", "hora"], kind="stable").reset_index(drop=True)


def cargar(cliente: Cliente, codigo: str = "CL", temporada: int = 2026) -> pd.DataFrame:
    """Partidos de una competición y temporada (año de inicio). 2 llamadas a la API."""
    pj = cliente.get(f"competitions/{codigo}/matches", season=temporada)
    ej = cliente.get(f"competitions/{codigo}/teams", season=temporada)
    return parsear(pj, ej, COMPETICIONES.get(codigo, codigo))


if __name__ == "__main__":
    import argparse

    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
    ap = argparse.ArgumentParser(description="Descarga la CL de football-data.org")
    ap.add_argument("--temporada", type=int, default=2026)
    ap.add_argument("--cache", type=Path, default=Path("../data/raw/football_data_org"))
    ap.add_argument("--salida", type=Path, default=None)
    ap.add_argument("--refrescar-horas", type=float, default=None,
                    help="volver a pedir si la copia del día es más vieja (por defecto, nunca)")
    a = ap.parse_args()
    df = cargar(Cliente(a.cache, refrescar_horas=a.refrescar_horas), "CL", a.temporada)
    salida = a.salida or Path(f"../data/interim/football_data_org_cl_{a.temporada}.parquet")
    salida.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(salida, index=False)
    print(f"{len(df)} partidos → {salida}")
    print(df.groupby(["fase", "estado"]).size().to_string())
