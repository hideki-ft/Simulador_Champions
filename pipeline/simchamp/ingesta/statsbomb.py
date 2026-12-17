"""Ingesta de StatsBomb Open Data — PLAN Fase 6, MODELO §6.6 y §6.7.

Fuente: https://github.com/statsbomb/open-data (JSON exportados de la API de StatsBomb).

    data/competitions.json                 competiciones y temporadas
    data/matches/<comp>/<season>.json      partidos de una temporada
    data/events/<match_id>.json            eventos de un partido (~3 MB cada uno)

Torneos (ids buscados por nombre en competitions.json; verificados el 2026-12-16):
Mundial 2018 (43/3) · Euro 2020 (55/43) · Mundial 2022 (43/106) · Euro 2024 (55/282).

Licencia (User Agreement de StatsBomb): uso libre para investigación con atribución
("StatsBomb Open Data" y el logo de StatsBomb al publicar análisis); los JSON NO se
redistribuyen. Por eso la caché va a data/raw/statsbomb/ y las salidas a data/interim/ (ambas
ignoradas por git, CLAUDE.md regla 5). Solo se publican coeficientes propios derivados
(public/data/xg_sintetico.json, public/data/envivo.json).

Convenciones de StatsBomb usadas aquí (verificadas con Brasil–Bélgica 2018, match 8650):
- period 1–2 = tiempo regular, 3–4 = prórroga, 5 = tanda de penales.
- minute es el reloj corrido: el 2T arranca en 45' y el descuento sigue contando (46', 47' en el
  1T; 91', 92' en el 2T). El evento "Half End" marca el final real de cada periodo, de donde
  sale el descuento real.
- Coordenadas en una cancha de 120×80 desde el punto de vista del equipo que ejecuta: el área
  rival es x ≥ 102 y 18 ≤ y ≤ 62.
- Gol = "Shot" con outcome "Goal" + evento "Own Goal For" (autogol a favor del equipo del evento).
- Roja = tarjeta "Red Card" o "Second Yellow" en "Foul Committed" o "Bad Behaviour".
- A puerta = outcome en {Goal, Saved, Saved to Post} (equivale a "Shots on Goal" de API-Football).
- Penal = shot.type "Penalty" en los periodos 1–4 (los de la tanda van aparte, en pen_l/pen_v).

Salidas (derivadas, NO se publican):
    data/interim/statsbomb_partidos.parquet  un partido por fila: 90', 120', penales, descuentos
    data/interim/statsbomb_tramos.parquet    equipo × tramo de 15' (0-15 … 75-90; el descuento
                                             cae en 30-45 y 75-90; la prórroga, aparte)
    data/interim/statsbomb_minutos.parquet   estado acumulado al cierre de cada minuto del reloj
                                             (marcador, rojas, conteos, xG de StatsBomb): es el
                                             "marcador minuto a minuto" de las repeticiones

Uso:
    python -m simchamp.ingesta.statsbomb [--torneos mundial_2018 euro_2020 ...] [--refrescar]
"""

from __future__ import annotations

import argparse
import gzip
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import requests

URL_BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
RAIZ = Path(__file__).resolve().parents[3]
DIR_CACHE = RAIZ / "data" / "raw" / "statsbomb"
INTERIM = RAIZ / "data" / "interim"
PAUSA = 0.2  # s entre descargas (cortesía con raw.githubusercontent.com)
ATRIBUCION = "StatsBomb Open Data"

# clave → (competition_name, season_name, nombre legible). Los ids se buscan en competitions.json.
TORNEOS = {
    "mundial_2018": ("FIFA World Cup", "2018", "Mundial 2018"),
    "euro_2020": ("UEFA Euro", "2020", "Euro 2020"),
    "mundial_2022": ("FIFA World Cup", "2022", "Mundial 2022"),
    "euro_2024": ("UEFA Euro", "2024", "Euro 2024"),
}
# ids verificados el 2026-12-16 (si StatsBomb los cambia, buscar_torneos avisa)
IDS_VERIFICADOS = {"mundial_2018": (43, 3), "euro_2020": (55, 43),
                   "mundial_2022": (43, 106), "euro_2024": (55, 282)}

FASES = {"Group Stage": "grupos", "Round of 16": "octavos", "Quarter-finals": "cuartos",
         "Semi-finals": "semis", "3rd Place Final": "tercer_puesto", "Final": "final"}

# Nombre de StatsBomb → trigrama FIFA en minúsculas (ids de selecciones, docs/esquemas.md).
CODIGOS_FIFA = {
    "Albania": "alb", "Argentina": "arg", "Australia": "aus", "Austria": "aut", "Belgium": "bel",
    "Brazil": "bra", "Cameroon": "cmr", "Canada": "can", "Colombia": "col", "Costa Rica": "crc",
    "Croatia": "cro", "Czech Republic": "cze", "Denmark": "den", "Ecuador": "ecu", "Egypt": "egy",
    "England": "eng", "Finland": "fin", "France": "fra", "Georgia": "geo", "Germany": "ger",
    "Ghana": "gha", "Hungary": "hun", "Iceland": "isl", "Iran": "irn", "Italy": "ita",
    "Japan": "jpn", "Mexico": "mex", "Morocco": "mar", "Netherlands": "ned", "Nigeria": "nga",
    "North Macedonia": "mkd", "Panama": "pan", "Peru": "per", "Poland": "pol", "Portugal": "por",
    "Qatar": "qat", "Romania": "rou", "Russia": "rus", "Saudi Arabia": "ksa", "Scotland": "sco",
    "Senegal": "sen", "Serbia": "srb", "Slovakia": "svk", "Slovenia": "svn", "South Korea": "kor",
    "Spain": "esp", "Sweden": "swe", "Switzerland": "sui", "Tunisia": "tun", "Turkey": "tur",
    "Ukraine": "ukr", "United States": "usa", "Uruguay": "uru", "Wales": "wal",
}

TRAMOS = ["0-15", "15-30", "30-45", "45-60", "60-75", "75-90", "prorroga"]
A_PUERTA = {"Goal", "Saved", "Saved to Post"}
ROJAS = {"Red Card", "Second Yellow"}
AREA_X, AREA_Y = 102.0, (18.0, 62.0)
CONTEOS = ["goles", "goles_penal", "tiros", "tiros_puerta", "tiros_area", "penales", "rojas"]


# ----------------------------------------------------------------------------- descarga

class Cliente:
    """GET con caché permanente en disco (JSON comprimido con gzip; los torneos ya no cambian)."""

    def __init__(self, dir_cache: Path = DIR_CACHE, refrescar: bool = False):
        self.dir = Path(dir_cache)
        self.refrescar = refrescar
        self._ultima = 0.0
        self._sesion = requests.Session()

    def get(self, ruta: str):
        archivo = self.dir / (ruta + ".gz")
        if archivo.exists() and not self.refrescar:
            with gzip.open(archivo, "rt", encoding="utf-8") as f:
                return json.load(f)
        ultimo_error = None
        for intento in range(3):
            espera = PAUSA - (time.monotonic() - self._ultima)
            if espera > 0:
                time.sleep(espera)
            try:
                r = self._sesion.get(f"{URL_BASE}/{ruta}", timeout=60)
                self._ultima = time.monotonic()
                r.raise_for_status()
                datos = r.json()
                break
            except (requests.RequestException, ValueError) as e:  # reintenta 3 veces
                ultimo_error = e
                time.sleep(2.0 * (intento + 1))
        else:
            raise RuntimeError(f"No se pudo descargar {ruta}: {ultimo_error}")
        archivo.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(archivo, "wt", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False)
        return datos


def buscar_torneos(competiciones: list[dict], claves=tuple(TORNEOS)) -> dict[str, tuple[int, int]]:
    """{clave: (competition_id, season_id)} buscando por nombre (masculino) en competitions.json."""
    ids = {}
    for clave in claves:
        comp, temp, _ = TORNEOS[clave]
        hallados = [(c["competition_id"], c["season_id"]) for c in competiciones
                    if c["competition_name"] == comp and c["season_name"] == temp
                    and c.get("competition_gender", "male") == "male"]
        if len(hallados) != 1:
            raise ValueError(f"{clave}: se esperaba 1 competición '{comp} {temp}', hay {len(hallados)}")
        ids[clave] = hallados[0]
        if clave in IDS_VERIFICADOS and hallados[0] != IDS_VERIFICADOS[clave]:
            print(f"AVISO: {clave} cambió de ids {IDS_VERIFICADOS[clave]} → {hallados[0]}")
    return ids


# ----------------------------------------------------------------------------- parseo

@dataclass
class Evento:
    """Evento de interés ya normalizado (un tiro, un gol o una roja)."""

    periodo: int
    minuto: int
    segundo: int
    equipo: str
    tipo: str            # "tiro" | "autogol" | "roja"
    gol: bool = False
    a_puerta: bool = False
    en_area: bool = False
    penal: bool = False
    xg: float = 0.0


def tramo(periodo: int, minuto: int) -> str:
    """Tramo de 15' del reloj. El descuento del 1T cae en 30-45 y el del 2T en 75-90."""
    if periodo == 1:
        return TRAMOS[min(max(minuto, 0) // 15, 2)]
    if periodo == 2:
        return TRAMOS[3 + min(max(minuto - 45, 0) // 15, 2)]
    return "prorroga"


def _en_area(loc) -> bool:
    return bool(loc) and loc[0] >= AREA_X and AREA_Y[0] <= loc[1] <= AREA_Y[1]


def _tarjeta(ev: dict) -> str | None:
    for campo in ("foul_committed", "bad_behaviour"):
        card = (ev.get(campo) or {}).get("card")
        if card:
            return card.get("name")
    return None


def eventos_de_interes(eventos: list[dict]) -> tuple[list[Evento], dict[int, float]]:
    """Eventos crudos de un partido → (tiros/goles/rojas, {periodo: minuto de fin real}).

    El fin real de cada periodo sale de "Half End" (minuto + segundo/60 del reloj corrido).
    """
    salida, fin = [], {}
    for ev in eventos:
        tipo, per = ev["type"]["name"], ev["period"]
        base = dict(periodo=per, minuto=ev["minute"], segundo=ev["second"], equipo=ev["team"]["name"])
        if tipo == "Half End":
            fin[per] = max(fin.get(per, 0.0), ev["minute"] + ev["second"] / 60.0)
        elif tipo == "Shot":
            s = ev["shot"]
            outcome = s["outcome"]["name"]
            salida.append(Evento(**base, tipo="tiro", gol=outcome == "Goal",
                                 a_puerta=outcome in A_PUERTA, en_area=_en_area(ev.get("location")),
                                 penal=s["type"]["name"] == "Penalty",
                                 xg=float(s.get("statsbomb_xg") or 0.0)))
        elif tipo == "Own Goal For":
            salida.append(Evento(**base, tipo="autogol", gol=True))
        elif _tarjeta(ev) in ROJAS:
            salida.append(Evento(**base, tipo="roja"))
    salida.sort(key=lambda e: (e.periodo, e.minuto, e.segundo))
    return salida, fin


def _conteo(e: Evento) -> dict[str, float]:
    """Aporte de un evento a cada contador (los de la tanda, periodo 5, no cuentan)."""
    tiro = e.tipo == "tiro"
    return dict(goles=float(e.gol), goles_penal=float(e.gol and e.penal), tiros=float(tiro),
                tiros_puerta=float(tiro and e.a_puerta), tiros_area=float(tiro and e.en_area),
                penales=float(tiro and e.penal), rojas=float(e.tipo == "roja"), xg_sb=e.xg)


def _fin_periodo(fin: dict[int, float], eventos: list[Evento], periodo: int) -> float | None:
    """Minuto de fin real del periodo; si falta "Half End", el último evento (o el teórico)."""
    if periodo in fin:
        return fin[periodo]
    teorico = {1: 45.0, 2: 90.0, 3: 105.0, 4: 120.0}[periodo]
    return max([e.minuto + e.segundo / 60 for e in eventos if e.periodo == periodo] + [teorico])


def resumir_partido(meta: dict, eventos: list[dict], torneo: str) -> tuple[dict, list[dict], list[dict]]:
    """Un partido → (fila de partidos, filas de tramos, filas de minutos)."""
    loc, vis = meta["home_team"]["home_team_name"], meta["away_team"]["away_team_name"]
    lado = {loc: "l", vis: "v"}
    evs, fin = eventos_de_interes(eventos)
    hubo_prorroga = any(e.periodo in (3, 4) for e in evs) or 3 in fin
    fin1, fin2 = _fin_periodo(fin, evs, 1), _fin_periodo(fin, evs, 2)

    # --- marcador a 90', 120' y tanda
    def goles(lado_, periodos):
        return int(sum(e.gol for e in evs if lado.get(e.equipo) == lado_ and e.periodo in periodos))

    gl90, gv90 = goles("l", (1, 2)), goles("v", (1, 2))
    gl120 = goles("l", (1, 2, 3, 4)) if hubo_prorroga else None
    gv120 = goles("v", (1, 2, 3, 4)) if hubo_prorroga else None
    hubo_tanda = any(e.periodo == 5 for e in evs)
    pen_l = goles("l", (5,)) if hubo_tanda else None
    pen_v = goles("v", (5,)) if hubo_tanda else None
    rojas = {s: sum(e.tipo == "roja" for e in evs if lado.get(e.equipo) == s and e.periodo <= 2) for s in "lv"}

    partido = dict(
        torneo=torneo, match_id=int(meta["match_id"]), fecha=pd.Timestamp(meta["match_date"]),
        hora=str(meta.get("kick_off") or "")[:5], fase=FASES.get(meta["competition_stage"]["name"], "otra"),
        local=loc, visita=vis, codigo_local=CODIGOS_FIFA.get(loc), codigo_visita=CODIGOS_FIFA.get(vis),
        gl90=gl90, gv90=gv90, gl120=gl120, gv120=gv120, pen_l=pen_l, pen_v=pen_v,
        gl_sb=int(meta["home_score"]), gv_sb=int(meta["away_score"]),
        rojas_l=int(rojas["l"]), rojas_v=int(rojas["v"]),
        fin_1t=fin1, fin_2t=fin2, descuento_1t=fin1 - 45.0, descuento_2t=fin2 - 90.0,
        prorroga=hubo_prorroga, tanda=hubo_tanda,
        xg_sb_l=float(sum(e.xg for e in evs if lado.get(e.equipo) == "l" and e.periodo <= 2)),
        xg_sb_v=float(sum(e.xg for e in evs if lado.get(e.equipo) == "v" and e.periodo <= 2)),
    )

    # --- tramos de 15' por equipo
    dur = {"0-15": 15.0, "15-30": 15.0, "30-45": fin1 - 30.0,
           "45-60": 15.0, "60-75": 15.0, "75-90": fin2 - 75.0}
    if hubo_prorroga:  # 30' + descuentos: (fin del 1T de la prórroga − 90) + (fin del 2T − 105)
        fin3, fin4 = _fin_periodo(fin, evs, 3) or 105.0, _fin_periodo(fin, evs, 4) or 120.0
        dur["prorroga"] = (fin3 - 90.0) + (fin4 - 105.0)
    filas_tramos = []
    for s, eq, rival in (("l", loc, vis), ("v", vis, loc)):
        for orden, t in enumerate(TRAMOS):
            if t not in dur:
                continue
            fila = dict(torneo=torneo, match_id=partido["match_id"], lado=s.upper(), equipo=eq,
                        rival=rival, tramo=t, orden=orden, minutos=float(dur[t]),
                        **{c: 0.0 for c in CONTEOS}, xg_sb=0.0)
            for e in evs:
                if lado.get(e.equipo) == s and e.periodo <= 4 and tramo(e.periodo, e.minuto) == t:
                    for c, v in _conteo(e).items():
                        fila[c] += v
            filas_tramos.append(fila)

    # --- estado acumulado al cierre de cada minuto del reloj (periodos 1 a 4)
    filas_min = []
    acum = {f"{c}_{s}": 0.0 for c in CONTEOS + ["xg_sb"] for s in "lv"}
    por_minuto: dict[tuple[int, int], list[Evento]] = {}
    for e in evs:
        if e.periodo <= 4:
            por_minuto.setdefault((e.periodo, e.minuto), []).append(e)
    periodos = [(1, 0, fin1), (2, 45, fin2)]
    if hubo_prorroga:
        periodos += [(3, 90, _fin_periodo(fin, evs, 3) or 105.0), (4, 105, _fin_periodo(fin, evs, 4) or 120.0)]
    for per, inicio, fin_p in periodos:
        ultimo = max(int(np.ceil(fin_p)) - 1, inicio)
        ultimo = max([ultimo] + [m for (p, m) in por_minuto if p == per])
        for m in range(inicio, ultimo + 1):
            for e in por_minuto.get((per, m), []):
                s = lado.get(e.equipo)
                if s is None:
                    continue
                for c, v in _conteo(e).items():
                    acum[f"{c}_{s}"] += v
            filas_min.append(dict(torneo=torneo, match_id=partido["match_id"], periodo=per, minuto=m,
                                  **{k: v for k, v in acum.items()}))
    return partido, filas_tramos, filas_min


def construir(cliente: Cliente, claves=tuple(TORNEOS)) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Descarga (con caché) y resume los torneos → (partidos, tramos, minutos)."""
    ids = buscar_torneos(cliente.get("competitions.json"), claves)
    partidos, tramos, minutos = [], [], []
    for clave in claves:
        comp, temp = ids[clave]
        metas = sorted(cliente.get(f"matches/{comp}/{temp}.json"), key=lambda m: (m["match_date"], m["match_id"]))
        for k, meta in enumerate(metas, 1):
            evs = cliente.get(f"events/{meta['match_id']}.json")
            p, t, m = resumir_partido(meta, evs, clave)
            partidos.append(p)
            tramos += t
            minutos += m
            if k % 16 == 0 or k == len(metas):
                print(f"  {clave}: {k}/{len(metas)} partidos")
    df_p = pd.DataFrame(partidos)
    for c in ["gl120", "gv120", "pen_l", "pen_v"]:
        df_p[c] = df_p[c].astype("Int64")
    df_t = pd.DataFrame(tramos)
    df_m = pd.DataFrame(minutos)
    for c in [c for c in df_m.columns if c.split("_")[0] in ("goles", "tiros", "penales", "rojas")]:
        df_m[c] = df_m[c].astype(int)
    return df_p, df_t, df_m


def verificar(df_p: pd.DataFrame) -> list[str]:
    """Chequeos de consistencia contra el marcador oficial de StatsBomb (home_score = 120')."""
    avisos = []
    g_l = df_p["gl120"].fillna(df_p["gl90"]).astype(int)
    g_v = df_p["gv120"].fillna(df_p["gv90"]).astype(int)
    malos = df_p[(g_l != df_p["gl_sb"]) | (g_v != df_p["gv_sb"])]
    for _, f in malos.iterrows():
        avisos.append(f"{f['match_id']} {f['local']}–{f['visita']}: eventos {f['gl120'] if pd.notna(f['gl120']) else f['gl90']}"
                      f"-{f['gv120'] if pd.notna(f['gv120']) else f['gv90']} vs StatsBomb {f['gl_sb']}-{f['gv_sb']}")
    sin_codigo = sorted(set(df_p.loc[df_p["codigo_local"].isna(), "local"]) | set(df_p.loc[df_p["codigo_visita"].isna(), "visita"]))
    if sin_codigo:
        avisos.append(f"selecciones sin código FIFA: {sin_codigo}")
    return avisos


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--torneos", nargs="+", default=list(TORNEOS), choices=list(TORNEOS))
    ap.add_argument("--cache", type=Path, default=DIR_CACHE)
    ap.add_argument("--salida", type=Path, default=INTERIM)
    ap.add_argument("--refrescar", action="store_true", help="vuelve a descargar aunque haya caché")
    a = ap.parse_args(argv)
    df_p, df_t, df_m = construir(Cliente(a.cache, a.refrescar), tuple(a.torneos))
    for aviso in verificar(df_p):
        print("AVISO:", aviso)
    a.salida.mkdir(parents=True, exist_ok=True)
    for nombre, df in (("partidos", df_p), ("tramos", df_t), ("minutos", df_m)):
        ruta = a.salida / f"statsbomb_{nombre}.parquet"
        df.to_parquet(ruta, index=False)
        print(f"{len(df)} filas → {ruta}")
    res = df_p.assign(goles90=df_p["gl90"] + df_p["gv90"]).groupby("torneo", sort=False).agg(
        partidos=("match_id", "size"), goles90_por_partido=("goles90", "mean"),
        prorrogas=("prorroga", "sum"), descuento_1t=("descuento_1t", "mean"), descuento_2t=("descuento_2t", "mean"))
    print(res.round(2).to_string())


if __name__ == "__main__":
    main()
