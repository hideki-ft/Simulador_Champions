"""Ingesta de openfootball/champions-league (CC0) — PLAN Fase 1, MODELO §9.

Lee los .txt de UCL/UEL/UECL (y las previas) y devuelve un partido por fila con el
marcador a 90', a 120' y los penales separados (CLAUDE.md regla 9: el modelo de goles usa
solo el 90').

Formato de openfootball (verificado en los archivos 2011-12 → 2025-26):
    "    21:00  Real Madrid CF (ESP)  v  VfB Stuttgart (GER)   3-1 (0-0)"
        sin prórroga: marcador final = 90'; el paréntesis es el descanso.
    "           Chelsea FC (ENG) v SSC Napoli (ITA)  4-1 a.e.t. (3-1, 1-0)"
        prórroga: 4-1 = 120'; (90', descanso). Si 90' = descanso sale uno solo: "(0-0)".
    "  ... 4-3 pen. 1-1 a.e.t. (1-1, 0-1)"   penales 4-3; 120' 1-1; 90' 1-1.
    "  ... 3-0    [awarded]"   adjudicado en mesa.   "  ... [cancelled]"   no se jugó.
Encabezados de fase: "▪ Group A", "▪ League, Matchday 3", "▪ Finals, Round of 16", ...
Fechas: "  Tue Sep 17 2024"; el año se omite mientras no cambia.
"""

from __future__ import annotations

import re
import time
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import requests

URL_BASE = "https://raw.githubusercontent.com/openfootball/champions-league/master"

# archivo → código de competición
COMPETICIONES = {
    "cl": "UCL",
    "el": "UEL",
    "conf": "UECL",
    "clq": "UCL_Q",
    "elq": "UEL_Q",
    "confq": "UECL_Q",
}
ARCHIVOS_POR_DEFECTO = ("cl", "el", "conf")  # PLAN Fase 1; las previas son opcionales

COLUMNAS = [
    "fecha", "hora", "competicion", "temporada", "fase", "fase_original", "jornada",
    "local", "pais_local", "visita", "pais_visita",
    "gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v",
    "estado", "neutral", "pierna",
]

_MESES = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
_DIAS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

_RE_FECHA = re.compile(r"^\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})(?: (\d{4}))?\s*$")
_RE_PARTIDO = re.compile(
    r"^\s+(?:(?P<hora>\d{2}[:.]\d{2})\s+)?"
    r"(?P<local>.+?) \((?P<pl>[A-Z]{3})\)\s+v\s+(?P<visita>.+?) \((?P<pv>[A-Z]{3})\)"
    r"\s*(?P<resto>.*?)\s*$"
)
_RE_MARCADOR = re.compile(
    r"^(?:(?P<penl>\d+)-(?P<penv>\d+) pen\. )?"
    r"(?P<l>\d+)-(?P<v>\d+)(?P<aet> a\.e\.t\.)?"
    r"(?: \((?P<p1l>\d+)-(?P<p1v>\d+)(?:, (?P<p2l>\d+)-(?P<p2v>\d+))?\))?"
    r"(?:\s+\[(?P<nota>\w+)\])?$"
)

# Encabezado (sin prefijo "Finals, ") → fase canónica. En las previas "Playoffs" es la
# ronda previa de playoff; se resuelve en _fase().
_FASES = {
    "final": "final",
    "semifinals": "semis",
    "quarterfinals": "cuartos",
    "round of 16": "octavos",
    "sechzehntelfinale": "dieciseisavos",
    "playoffs": "playoff",
    "play-offs": "playoff",
    "round 1": "previa_1", "1. round": "previa_1",
    "round 2": "previa_2", "2. round": "previa_2",
    "round 3": "previa_3", "3. round": "previa_3",
}


def _fase(encabezado: str, previa: bool) -> tuple[str, int | None]:
    """Normaliza un encabezado '▪ ...' → (fase canónica, jornada o None)."""
    texto = encabezado.strip()
    jornada = None
    m = re.search(r"Matchday (\d+)$", texto)
    if m:
        jornada = int(m.group(1))
        texto = texto[: m.start()].rstrip(", ")
    if texto.startswith("Finals, "):
        texto = texto[len("Finals, "):]
    clave = texto.lower()
    if re.fullmatch(r"(group|gruppe)( [a-l])?|league( phase)?", clave):
        return "liga", jornada
    if clave not in _FASES:
        raise ValueError(f"Fase desconocida: {encabezado!r}")
    fase = _FASES[clave]
    if previa and fase == "playoff":
        fase = "previa_playoff"
    return fase, jornada


def _neutral(fase: str, temporada: str, competicion: str) -> bool:
    """Sede neutral: la final siempre; en la UCL 2019-20, cuartos a final (Lisboa, ago 2020).

    TODO(verificar): partidos trasladados a sede neutral por COVID en 2020-21 (UCL/UEL)
    y la final 2011-12 en el estadio del Bayern. openfootball no trae la sede.
    """
    if fase == "final":
        return True
    return competicion == "UCL" and temporada == "2019-20" and fase in {"cuartos", "semis"}


def _marcador(resto: str) -> dict:
    """Interpreta la cola de la línea de partido. Ver formato en el docstring del módulo."""
    vacio = dict(gl90=None, gv90=None, gl120=None, gv120=None, pen_l=None, pen_v=None)
    if resto in ("", "[cancelled]", "[postponed]"):
        return vacio | {"estado": "cancelado" if resto == "[cancelled]" else "pendiente"}
    m = _RE_MARCADOR.match(resto)
    if not m:
        raise ValueError(f"Marcador no reconocido: {resto!r}")
    g = {k: (int(v) if v is not None and k != "aet" and k != "nota" else v)
         for k, v in m.groupdict().items()}
    nota = g["nota"]
    if nota not in (None, "awarded"):
        raise ValueError(f"Nota desconocida: {resto!r}")
    estado = "adjudicado" if nota == "awarded" else "jugado"
    if g["aet"]:
        if g["p1l"] is None:
            raise ValueError(f"Prórroga sin marcador a 90': {resto!r}")
        return dict(gl90=g["p1l"], gv90=g["p1v"], gl120=g["l"], gv120=g["v"],
                    pen_l=g["penl"], pen_v=g["penv"], estado=estado)
    if g["penl"] is not None:
        raise ValueError(f"Penales sin prórroga: {resto!r}")
    return vacio | dict(gl90=g["l"], gv90=g["v"], estado=estado)


def _fecha(dia_sem: str, mes_txt: str, dia: str, anio_txt: str | None,
           anio_inicio: int, linea: str) -> date:
    """Fecha de una línea '  Tue Sep 17 [2024]'.

    Sin año explícito, el año es el de inicio de la temporada o el siguiente y lo decide
    el día de la semana (una misma fecha cae en días distintos en años consecutivos),
    dentro de la ventana 1-jun del año de inicio → 31-ago del siguiente.
    No sirve "arrastrar" el año: los archivos por grupos reinician el calendario en cada
    grupo, y la UCL 2019-20 terminó en agosto de 2020.
    """
    candidatos = [int(anio_txt)] if anio_txt else [anio_inicio, anio_inicio + 1]
    ventana = (date(anio_inicio, 6, 1), date(anio_inicio + 1, 8, 31))  # previas → final 2020
    for anio in candidatos:
        f = date(anio, _MESES[mes_txt], int(dia))
        if _DIAS[f.weekday()] == dia_sem and ventana[0] <= f <= ventana[1]:
            return f
    raise ValueError(f"Fecha inconsistente con el día de la semana, línea {linea}")


def parsear_texto(texto: str, competicion: str, temporada: str) -> list[dict]:
    """Parsea un .txt de openfootball → lista de partidos (dicts con COLUMNAS).

    temporada = 'AAAA-AA'. El año de cada fecha sale de _fecha().
    """
    previa = competicion.endswith("_Q")
    anio_inicio = int(temporada[:4])
    fecha: date | None = None
    hora: str | None = None
    fase = fase_original = None
    jornada = None
    partidos: list[dict] = []

    for n, linea in enumerate(texto.splitlines(), 1):
        if not linea.strip() or linea.startswith(("#", "=")):
            continue
        if linea.startswith("▪"):
            fase_original = linea[1:].strip()
            fase, jornada = _fase(fase_original, previa)
            hora = None
            continue
        m = _RE_FECHA.match(linea)
        if m:
            fecha = _fecha(*m.groups(), anio_inicio=anio_inicio, linea=f"{n}: {linea!r}")
            hora = None
            continue
        m = _RE_PARTIDO.match(linea)
        if not m:
            raise ValueError(f"línea {n} no reconocida: {linea!r}")
        if fecha is None or fase is None:
            raise ValueError(f"línea {n}: partido antes de fecha o fase")
        if m["hora"]:
            hora = m["hora"].replace(".", ":")
        partidos.append(dict(
            fecha=fecha, hora=hora, competicion=competicion, temporada=temporada,
            fase=fase, fase_original=fase_original, jornada=jornada,
            local=m["local"].strip(), pais_local=m["pl"],
            visita=m["visita"].strip(), pais_visita=m["pv"],
            **_marcador(m["resto"]),
            neutral=_neutral(fase, temporada, competicion),
        ))
    _asignar_piernas(partidos)
    return partidos


def _asignar_piernas(partidos: list[dict]) -> None:
    """pierna = 1 (ida) / 2 (vuelta) en eliminatorias a doble partido; 0 si es partido único.

    Se empareja por par no ordenado de equipos dentro de la fase. Fase de liga → 0.
    """
    vistos: dict[tuple, dict] = {}
    for p in partidos:
        p["pierna"] = 0
        if p["fase"] == "liga":
            continue
        clave = (p["fase"], frozenset((p["local"], p["visita"])))
        if clave in vistos:
            vistos[clave]["pierna"] = 1
            p["pierna"] = 2
        else:
            vistos[clave] = p


def descargar(temporada: str, archivo: str, dir_cache: Path, pausa: float = 0.5) -> str | None:
    """Baja un .txt a dir_cache/<temporada>/<archivo>.txt (no repite si ya está).

    Devuelve el texto o None si el archivo no existe en openfootball (404).
    """
    ruta = dir_cache / temporada / f"{archivo}.txt"
    if ruta.exists():
        return ruta.read_text(encoding="utf-8")
    r = requests.get(f"{URL_BASE}/{temporada}/{archivo}.txt", timeout=30)
    time.sleep(pausa)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(r.text, encoding="utf-8")
    return r.text


def temporadas(desde: int = 2011, hasta: int = 2025) -> list[str]:
    """['2011-12', ..., '2025-26'] (año de inicio inclusive)."""
    return [f"{a}-{str(a + 1)[-2:]}" for a in range(desde, hasta + 1)]


def cargar(dir_cache: Path, lista_temporadas: list[str] | None = None,
           archivos: tuple[str, ...] = ARCHIVOS_POR_DEFECTO) -> pd.DataFrame:
    """Descarga (con caché) y parsea todo → DataFrame con COLUMNAS, ordenado por fecha."""
    filas: list[dict] = []
    for temp in lista_temporadas or temporadas():
        for arch in archivos:
            texto = descargar(temp, arch, dir_cache)
            if texto is not None:
                filas.extend(parsear_texto(texto, COMPETICIONES[arch], temp))
    df = pd.DataFrame(filas, columns=COLUMNAS)
    for c in ["gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v", "jornada"]:
        df[c] = df[c].astype("Int64")
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df.sort_values(["fecha", "hora", "competicion"], kind="stable").reset_index(drop=True)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Descarga y parsea openfootball/champions-league")
    ap.add_argument("--cache", type=Path, default=Path("../data/raw/openfootball"))
    ap.add_argument("--salida", type=Path, default=Path("../data/interim/openfootball.parquet"))
    ap.add_argument("--previas", action="store_true", help="incluir clq/elq/confq")
    a = ap.parse_args()
    arch = tuple(COMPETICIONES) if a.previas else ARCHIVOS_POR_DEFECTO
    df = cargar(a.cache, archivos=arch)
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(a.salida, index=False)
    print(f"{len(df)} partidos → {a.salida} ({datetime.now():%Y-%m-%d %H:%M})")
    print(df.groupby(["temporada", "competicion"]).size().unstack(fill_value=0).to_string())
