"""Ingesta de OddsPapi — cuotas de CIERRE históricas de la UCL (Pinnacle) — PLAN Fase 1/3, MODELO §9.

Para qué: tener cuotas UCL históricas (hoy 0 %) y así evaluar el mercado y la mezcla de §4.3
también en la UCL. Presupuesto del plan gratis: 250 llamadas/mes → caché obligatoria: una
respuesta guardada en data/raw/oddspapi/ NUNCA se vuelve a pedir (no hay caducidad: los cierres
históricos no cambian) y un contador mensual corta antes de pasarse.

Key: ODDSPAPI_KEY en .env (gitignored) o GitHub Secret. Va como parámetro `apiKey` en la URL
(PLAN Fase 1), por eso el proxy de la nube de Claude no puede inyectarla: corre local o en Actions.
TODO(pendiente-hideki): crear la key (docs/PENDIENTES.md).

TODO(verificar): no hay documentación de endpoints a mano. Todo lo que depende del formato de la
API está en las constantes de abajo y en `parsear_cuotas`, y se probó solo con respuestas
SIMULADAS que siguen este supuesto:
    GET {URL}/fixtures?tournamentId=..&from=AAAA-MM-DD&to=AAAA-MM-DD
        → [ {"fixtureId": "...", "startTime": "2025-09-16T16:45:00Z",
             "participant1Name": "Athletic Club", "participant2Name": "Arsenal"} ]
    GET {URL}/historical-odds?fixtureId=..&bookmakers=pinnacle
        → {"fixtureId": "...", "bookmakers": {"pinnacle": {"markets": {
              "101": {"outcomes": {"101": {"players": {"0": [ {"createdAt": "...", "price": 4.1}, ... ]}},
                                   "102": {...}, "103": {...}}},
              "1010": {"outcomes": {"1010": {...over 2.5...}, "1011": {...under 2.5...}}}}}}}
    (lista de cambios de precio por resultado; el cierre = el último antes del inicio).
Al tener la documentación: ajustar las constantes, cambiar los fixtures de tests/test_oddspapi.py
por una respuesta real recortada y quitar este TODO.
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[3]
URL = "https://api.oddspapi.io/v4"        # TODO(verificar)
PRESUPUESTO_MES = 250                      # llamadas/mes del plan gratis (PLAN Fase 1)
CASA = "pinnacle"                          # TODO(verificar) id de la casa
MERCADO_1X2 = "101"                        # TODO(verificar)
RESULTADOS_1X2 = {"101": "cuota_l", "102": "cuota_e", "103": "cuota_v"}  # TODO(verificar)
MERCADO_OU25 = "1010"                      # TODO(verificar)
RESULTADOS_OU25 = {"1010": "cuota_over25", "1011": "cuota_under25"}     # TODO(verificar)
COLS = ["id_fixture", "inicio", "local", "visita", "cuota_l", "cuota_e", "cuota_v",
        "cuota_over25", "cuota_under25", "casa_cuota"]


def _key() -> str | None:
    try:
        from dotenv import load_dotenv
        load_dotenv(RAIZ / ".env")
    except ImportError:  # pragma: no cover
        pass
    return os.getenv("ODDSPAPI_KEY") or None


class Cliente:
    """GET con caché permanente (una llamada jamás se repite) y tope mensual de llamadas."""

    def __init__(self, dir_cache: Path = RAIZ / "data" / "raw" / "oddspapi", hoy: date | None = None,
                 key: str | None = None):
        self.dir = Path(dir_cache)
        self.hoy = hoy or date.today()
        self.key = key if key is not None else _key()

    def _uso(self) -> tuple[Path, dict]:
        ruta = self.dir / f"uso_{self.hoy:%Y-%m}.json"
        return ruta, (json.loads(ruta.read_text()) if ruta.exists() else {"llamadas": 0})

    def get(self, ruta: str, **params):
        nombre = ruta.strip("/").replace("/", "_") + "".join(f"_{k}-{v}" for k, v in sorted(params.items()))
        archivo = self.dir / "respuestas" / f"{nombre}.json"
        if archivo.exists():
            return json.loads(archivo.read_text(encoding="utf-8"))
        if not self.key:
            raise RuntimeError("Falta ODDSPAPI_KEY en .env — TODO(pendiente-hideki), ver docs/PENDIENTES.md")
        ruta_uso, uso = self._uso()
        if uso["llamadas"] + 1 > PRESUPUESTO_MES:
            raise RuntimeError(f"Presupuesto mensual agotado ({uso['llamadas']}/{PRESUPUESTO_MES} llamadas)")
        r = requests.get(f"{URL}/{ruta.strip('/')}", params={**params, "apiKey": self.key}, timeout=30)
        uso["llamadas"] += 1  # se cuenta aunque falle: la API la cobra igual — TODO(verificar)
        ruta_uso.parent.mkdir(parents=True, exist_ok=True)
        ruta_uso.write_text(json.dumps(uso), encoding="utf-8")
        r.raise_for_status()
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(r.text, encoding="utf-8")
        return r.json()

    def fixtures(self, torneo: str, desde: str, hasta: str):
        return self.get("fixtures", tournamentId=torneo, **{"from": desde, "to": hasta})

    def cuotas_historicas(self, fixture: str):
        return self.get("historical-odds", fixtureId=fixture, bookmakers=CASA)


def _cierre(serie, inicio: pd.Timestamp | None) -> float | None:
    """Último precio antes del inicio (cuota de cierre). `serie`: lista de {createdAt, price} o un número."""
    if isinstance(serie, (int, float)):
        return float(serie)
    if not serie:
        return None
    pts = sorted(serie, key=lambda p: p.get("createdAt", ""))
    if inicio is not None:
        previos = [p for p in pts if pd.Timestamp(p.get("createdAt")) <= inicio]
        pts = previos or pts[:1]
    return float(pts[-1]["price"])


def parsear_cuotas(resp: dict, inicio=None) -> dict:
    """Cuotas de cierre de un fixture en nuestro esquema (TODO(verificar) formato, ver docstring)."""
    t0 = pd.Timestamp(inicio) if inicio is not None else None
    mercados = resp.get("bookmakers", {}).get(CASA, {}).get("markets", {})
    out = {k: None for k in COLS[4:9]}
    for mercado, nombres in ((MERCADO_1X2, RESULTADOS_1X2), (MERCADO_OU25, RESULTADOS_OU25)):
        res = mercados.get(mercado, {}).get("outcomes", {})
        for id_res, col in nombres.items():
            jugadores = res.get(id_res, {}).get("players", {})
            out[col] = _cierre(jugadores.get("0"), t0)
    out["casa_cuota"] = CASA if all(out[c] for c in ("cuota_l", "cuota_e", "cuota_v")) else None
    return out


def parsear_fixtures(resp) -> pd.DataFrame:
    filas = [dict(id_fixture=f.get("fixtureId"), inicio=f.get("startTime"), local=f.get("participant1Name"),
                  visita=f.get("participant2Name")) for f in (resp if isinstance(resp, list) else resp.get("data", []))]
    return pd.DataFrame(filas, columns=COLS[:4])


def cuotas_torneo(cliente: Cliente, torneo: str, desde: str, hasta: str) -> pd.DataFrame:
    """Fixtures de un rango y sus cierres (1 llamada por fixture: usar rangos chicos y priorizar)."""
    fx = parsear_fixtures(cliente.fixtures(torneo, desde, hasta))
    filas = [{**f, **parsear_cuotas(cliente.cuotas_historicas(f["id_fixture"]), f["inicio"])}
             for f in fx.to_dict("records")]
    df = pd.DataFrame(filas, columns=COLS)
    for c in COLS[4:9]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df
