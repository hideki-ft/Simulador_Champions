"""Ingesta de The Odds API v4 — cuotas ACTUALES 1X2 y over/under 2.5 (MODELO §4.2, §9).

Para qué: los λ implícitos del mercado (`lambdas_mercado` de params_ucl.json) de los partidos UCL
pendientes. Solo cuotas actuales: el histórico de esta API es de pago.

Key: ODDS_API_KEY en .env (gitignored) o GitHub Secret. La API la pide como parámetro `apiKey`
en la URL, así que el proxy de la nube de Claude no puede inyectarla: corre local o en Actions.
TODO(pendiente-hideki): crear la key (ver docs/PENDIENTES.md).

Presupuesto: plan gratis de 500 créditos/mes; cada GET a /odds cuesta n_mercados × n_regiones
créditos (con markets=h2h,totals y regions=eu, 2 créditos). TODO(verificar) contra la página de
precios vigente. Caché diaria en data/raw/the_odds_api/AAAA-MM-DD/ (nunca se repite una llamada en
el día) y contador mensual en data/raw/the_odds_api/uso_AAAA-MM.json que corta antes de pasarse.

Formato de respuesta (documentación v4; TODO(verificar) con una respuesta real):
    [ { "id": "...", "sport_key": "soccer_uefa_champs_league", "commence_time": "2027-01-20T20:00:00Z",
        "home_team": "Arsenal", "away_team": "Inter Milan",
        "bookmakers": [ { "key": "pinnacle", "title": "Pinnacle", "last_update": "...",
            "markets": [ { "key": "h2h", "outcomes": [ {"name": "Arsenal", "price": 1.9},
                                                       {"name": "Inter Milan", "price": 4.2},
                                                       {"name": "Draw", "price": 3.7} ] },
                         { "key": "totals", "outcomes": [ {"name": "Over", "price": 1.95, "point": 2.5},
                                                          {"name": "Under", "price": 1.9, "point": 2.5} ] } ] } ] } ]
Esquema de salida (el de partidos.parquet): cuota_l, cuota_e, cuota_v, cuota_over25, cuota_under25,
casa_cuota ('pinnacle' si está; si no, 'promedio' de las casas, como Football-Data.co.uk).
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[3]
URL = "https://api.the-odds-api.com/v4"
DEPORTE_UCL = "soccer_uefa_champs_league"
PRESUPUESTO_MES = 500   # créditos del plan gratis — TODO(verificar)
EMPATE = "Draw"         # nombre del resultado empate en h2h — TODO(verificar)
COLS = ["id_evento", "inicio", "fecha", "local", "visita", "cuota_l", "cuota_e", "cuota_v",
        "cuota_over25", "cuota_under25", "casa_cuota", "n_casas"]


def _key() -> str | None:
    try:
        from dotenv import load_dotenv
        load_dotenv(RAIZ / ".env")
    except ImportError:  # pragma: no cover
        pass
    return os.getenv("ODDS_API_KEY") or None


class Cliente:
    """GET con caché diaria y tope de créditos mensual. La key nunca se escribe en disco."""

    def __init__(self, dir_cache: Path = RAIZ / "data" / "raw" / "the_odds_api", hoy: date | None = None,
                 key: str | None = None):
        self.base = Path(dir_cache)
        self.hoy = hoy or date.today()
        self.dir = self.base / self.hoy.isoformat()
        self.key = key if key is not None else _key()

    def _uso(self) -> tuple[Path, dict]:
        ruta = self.base / f"uso_{self.hoy:%Y-%m}.json"
        return ruta, (json.loads(ruta.read_text()) if ruta.exists() else {"creditos": 0, "llamadas": 0})

    def get(self, ruta: str, costo: int = 1, **params) -> list | dict:
        nombre = ruta.strip("/").replace("/", "_") + "".join(f"_{k}-{v}" for k, v in sorted(params.items()))
        archivo = self.dir / f"{nombre.replace(',', '+')}.json"
        if archivo.exists():
            return json.loads(archivo.read_text(encoding="utf-8"))
        if not self.key:
            raise RuntimeError("Falta ODDS_API_KEY en .env — TODO(pendiente-hideki), ver docs/PENDIENTES.md")
        ruta_uso, uso = self._uso()
        if uso["creditos"] + costo > PRESUPUESTO_MES:
            raise RuntimeError(f"Presupuesto mensual agotado ({uso['creditos']}/{PRESUPUESTO_MES} créditos)")
        r = requests.get(f"{URL}/{ruta.strip('/')}", params={**params, "apiKey": self.key}, timeout=30)
        r.raise_for_status()
        self.dir.mkdir(parents=True, exist_ok=True)
        archivo.write_text(r.text, encoding="utf-8")
        usados = r.headers.get("x-requests-used")
        uso = {"creditos": int(usados) if usados and usados.isdigit() else uso["creditos"] + costo,
               "llamadas": uso["llamadas"] + 1, "restantes": r.headers.get("x-requests-remaining")}
        ruta_uso.write_text(json.dumps(uso), encoding="utf-8")
        return r.json()

    def cuotas(self, deporte: str = DEPORTE_UCL, regiones: str = "eu", mercados: str = "h2h,totals") -> list:
        costo = len(mercados.split(",")) * len(regiones.split(","))
        return self.get(f"sports/{deporte}/odds", costo=costo, regions=regiones, markets=mercados,
                        oddsFormat="decimal", dateFormat="iso")


def _cuotas_casa(casa: dict, local: str, visita: str) -> dict:
    out = {}
    for m in casa.get("markets", []):
        if m.get("key") == "h2h":
            precio = {o.get("name"): o.get("price") for o in m.get("outcomes", [])}
            out.update(cuota_l=precio.get(local), cuota_e=precio.get(EMPATE), cuota_v=precio.get(visita))
        elif m.get("key") == "totals":
            for o in m.get("outcomes", []):
                if o.get("point") == 2.5 and o.get("name") in ("Over", "Under"):
                    out["cuota_over25" if o["name"] == "Over" else "cuota_under25"] = o.get("price")
    return out


def parsear(eventos: list) -> pd.DataFrame:
    """Un renglón por evento: Pinnacle si trae 1X2; si no, promedio de las casas con cada cuota."""
    filas = []
    for ev in eventos:
        local, visita = ev.get("home_team"), ev.get("away_team")
        casas = {c.get("key"): _cuotas_casa(c, local, visita) for c in ev.get("bookmakers", [])}
        fila = dict(id_evento=ev.get("id"), inicio=ev.get("commence_time"), local=local, visita=visita)
        pin = casas.get("pinnacle", {})
        if all(pin.get(k) for k in ("cuota_l", "cuota_e", "cuota_v")):
            fila.update({k: pin.get(k) for k in COLS[5:10]}, casa_cuota="pinnacle", n_casas=1)
        else:
            for k in COLS[5:10]:
                v = [c[k] for c in casas.values() if c.get(k)]
                fila[k] = float(np.mean(v)) if v else np.nan
            fila.update(casa_cuota="promedio", n_casas=len(casas))
        filas.append(fila)
    df = pd.DataFrame(filas, columns=[c for c in COLS if c != "fecha"])
    df["fecha"] = pd.to_datetime(df["inicio"], utc=True).dt.tz_convert(None).dt.normalize()
    for c in COLS[5:10]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[COLS]


def mapear_ids(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """local_id / visita_id por nombre normalizado contra todos los alias conocidos.

    Los nombres sin coincidencia se devuelven para agregarlos a data/ref/alias_equipos.csv con
    fuente 'the_odds_api' (revisión manual, como en la Fase 1).
    """
    from simchamp.normalizar.equipos import cargar_ref, clave

    eq, al = cargar_ref()
    m = {clave(n): i for n, i in zip(al["nombre_fuente"], al["id"])}
    m.update({clave(n): i for n, i in zip(eq["nombre"], eq["id"])})
    m.update({clave(n): i for n, i in zip(al.loc[al["fuente"] == "the_odds_api", "nombre_fuente"],
                                           al.loc[al["fuente"] == "the_odds_api", "id"])})
    out = df.copy()
    out["local_id"] = out["local"].map(lambda n: m.get(clave(n)))
    out["visita_id"] = out["visita"].map(lambda n: m.get(clave(n)))
    sin = sorted(set(out.loc[out["local_id"].isna(), "local"]) | set(out.loc[out["visita_id"].isna(), "visita"]))
    return out, sin


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Cuotas actuales de la UCL (The Odds API) → data/interim")
    ap.add_argument("--salida", type=Path, default=RAIZ / "data" / "interim" / "cuotas_actuales_ucl.parquet")
    a = ap.parse_args()
    d, sin = mapear_ids(parsear(Cliente().cuotas()))
    d.to_parquet(a.salida, index=False)
    print(f"{len(d)} eventos → {a.salida}; sin id: {sin}")
