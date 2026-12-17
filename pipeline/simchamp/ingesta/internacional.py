"""Partidos internacionales de selecciones con marcador a 90' — PLAN Fase 3b, MODELO §2 y §9.

Fuentes (licencia verificada en cada repositorio; docs/decisiones.md 2026-12-17):
  - martj42/international_results (CC0 1.0 Universal): results.csv trae el marcador FINAL
    (incluye la prórroga, no los penales), shootouts.csv las definiciones por penales y
    goalscorers.csv el minuto de cada gol. El descuento del segundo tiempo se anota como 90, así
    que un gol con minuto > 90 es de prórroga.
  - openfootball/worldcup (CC0 1.0): Mundiales 2018, 2022 y 2026 con grupos, fases, marcador a
    90', prórroga y penales escritos explícitamente ("1-1 a.e.t. (1-1, 0-1), 3-4 pen.").

Marcador a 90' (regla 9 de CLAUDE.md):
    gl90 = goles finales − goles con minuto > 90 (goalscorers.csv)
  Si goalscorers.csv no cubre el partido (sus goles no suman el marcador) y hubo penales, gl90
  queda igual al marcador final con fiable_90 = False: pudo haber goles de prórroga que se
  compensaron. Un partido ganado en la prórroga sin goleadores registrados no se puede detectar
  y queda con el marcador final (fuera de los torneos grandes es raro). En los Mundiales manda
  openfootball; un test verifica que las dos fuentes coincidan.

Salida data/interim/internacional.parquet (columnas de partidos.parquet y algunas propias):
    id_partido, fecha, competicion (categoría de K de MODELO §2: MUN, CONT, ELIM, OTRO, AMI),
    torneo, temporada, fase, grupo, jornada, pierna, local_id, visita_id, neutral, estado,
    gl90, gv90, gl120, gv120, pen_l, pen_v, ganador_pen, ciudad, pais_sede, k_elo, fiable_90, fuente
Ids: trigrama FIFA en minúsculas (data/ref/selecciones.csv). Una selección que no es miembro de la
FIFA (Martinica, Jersey, ...) queda como "x-<nombre>": entra al Elo igual que en eloratings.net.

Uso:
    python -m simchamp.ingesta.internacional          # baja lo que falte a data/raw y escribe
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from simchamp.normalizar.equipos import slug

RAIZ = Path(__file__).resolve().parents[3]
RAW = RAIZ / "data" / "raw" / "internacional"
REF = RAIZ / "data" / "ref"
INTERIM = RAIZ / "data" / "interim"

URL_MJ = "https://raw.githubusercontent.com/martj42/international_results/master/"
URL_WC = "https://raw.githubusercontent.com/openfootball/worldcup/master/"
ARCHIVOS_MJ = ("results.csv", "shootouts.csv", "goalscorers.csv")
MUNDIALES = {2018: "2018--russia", 2022: "2022--qatar", 2026: "2026--canada-usa-mexico"}
SEDE_UNICA = {2018: "RUS", 2022: "QAT"}
CIUDADES_2026 = {"Mexico City": "MEX", "Guadalajara": "MEX", "Monterrey": "MEX",
                 "Toronto": "CAN", "Vancouver": "CAN"}  # el resto de las sedes es USA
PARES = (("local", "visita"), ("local_id", "visita_id"), ("gl90", "gv90"), ("gl120", "gv120"),
         ("pen_l", "pen_v"))
GIRO = {a: b for x, y in PARES for a, b in ((x, y), (y, x))}
# openfootball escribe las rondas en plural en 2018/2022 ("Quarter-finals") y en singular en
# 2026 ("Quarter-final"): se aceptan las dos. Una sección desconocida es un error (antes heredaba
# en silencio la fase anterior y los cuartos y semis de 2026 quedaban como "octavos").
FASES = {"Round of 32": "dieciseisavos", "Round of 16": "octavos",
         "Quarter-finals": "cuartos", "Quarter-final": "cuartos",
         "Semi-finals": "semis", "Semi-final": "semis",
         "Match for third place": "tercer_puesto", "Final": "final"}

# K por categoría de torneo (MODELO §2, réplica de eloratings.net).
K_CATEGORIA = {"MUN": 60, "CONT": 50, "ELIM": 40, "OTRO": 30, "AMI": 20}
# TODO(verificar) contra eloratings.net: Copa Confederaciones y Finalissima como "continental"
# (50) y las Nations League como "eliminatorias" (40). MODELO §2 no las nombra.
CONTINENTALES = {"UEFA Euro", "Copa América", "African Cup of Nations", "AFC Asian Cup", "Gold Cup",
                 "CONCACAF Championship", "Oceania Nations Cup", "Confederations Cup",
                 "CONMEBOL–UEFA Cup of Champions"}
BASES_ELIMINATORIA = {"FIFA World Cup", "UEFA Euro", "Copa América", "African Cup of Nations",
                      "AFC Asian Cup", "Gold Cup", "CONCACAF Championship", "Oceania Nations Cup"}
NATIONS_LEAGUE = {"UEFA Nations League", "CONCACAF Nations League",
                  "CONCACAF Nations League qualification"}


def categoria(torneo: str) -> str:
    """Categoría de K de MODELO §2: MUN 60 · CONT 50 · ELIM 40 · OTRO 30 · AMI 20."""
    if torneo == "FIFA World Cup":
        return "MUN"
    if torneo in CONTINENTALES:
        return "CONT"
    base = torneo.removesuffix(" qualification")
    if (base != torneo and base in BASES_ELIMINATORIA) or torneo in NATIONS_LEAGUE:
        return "ELIM"
    return "AMI" if torneo == "Friendly" else "OTRO"


# ---------------------------------------------------------------- descarga y nombres


def descargar(destino: Path = RAW, forzar: bool = False) -> None:
    """Baja a data/raw/internacional lo que falte (raw.githubusercontent.com, sin API key)."""
    rutas = [(URL_MJ + f, destino / "martj42" / f) for f in ARCHIVOS_MJ]
    for carpeta in MUNDIALES.values():
        rutas += [(URL_WC + f"{carpeta}/{f}", destino / "worldcup" / carpeta / f)
                  for f in ("cup.txt", "cup_finals.txt")]
    for url, ruta in rutas:
        if ruta.exists() and not forzar:
            continue
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(r.content)


def cargar_selecciones() -> pd.DataFrame:
    return pd.read_csv(REF / "selecciones.csv", dtype=str, keep_default_na=False)


def mapa_nombres(sel: pd.DataFrame | None = None) -> dict[str, str]:
    """Nombre en la fuente (y sus alias) → trigrama FIFA en minúsculas."""
    sel = cargar_selecciones() if sel is None else sel
    m: dict[str, str] = {}
    for _, x in sel.iterrows():
        m[x["nombre_fuente"]] = x["id"]
        for a in filter(None, x["alias"].split("|")):
            m[a] = x["id"]
    return m


def id_seleccion(nombre: str, mapa: dict[str, str]) -> str:
    return mapa.get(nombre) or "x-" + slug(nombre)


# ---------------------------------------------------------------- martj42


def goles_prorroga(goleadores: pd.DataFrame) -> pd.DataFrame:
    """Por partido (date, home_team, away_team): goles registrados y goles de prórroga de cada lado."""
    g = goleadores.copy()
    pr = g["minute"].astype(float) > 90
    local = g["team"] == g["home_team"]
    g["n_goles_reg"] = 1
    g["pr_l"] = (pr & local).astype(int)
    g["pr_v"] = (pr & ~local).astype(int)
    return g.groupby(["date", "home_team", "away_team"], as_index=False)[["n_goles_reg", "pr_l", "pr_v"]].sum()


def leer_martj42(dir_: Path, mapa: dict[str, str]) -> pd.DataFrame:
    """results + shootouts + goalscorers → esquema unificado con marcador a 90'."""
    r = pd.read_csv(dir_ / "results.csv", parse_dates=["date"])
    s = pd.read_csv(dir_ / "shootouts.csv", parse_dates=["date"])
    g = pd.read_csv(dir_ / "goalscorers.csv", parse_dates=["date"])
    clave = ["date", "home_team", "away_team"]
    r = r.merge(goles_prorroga(g), on=clave, how="left")
    s = s.drop_duplicates(clave)[clave + ["winner"]]
    r = r.merge(s, on=clave, how="left")
    for c in ("n_goles_reg", "pr_l", "pr_v"):
        r[c] = r[c].fillna(0).astype(int)
    jugado = r["home_score"].notna() & r["away_score"].notna()
    gl, gv = r["home_score"], r["away_score"]
    total = gl + gv
    cubierto = r["n_goles_reg"] == total
    penales = r["winner"].notna()
    prorroga = (r["pr_l"] + r["pr_v"]) > 0
    df = pd.DataFrame({
        "fecha": r["date"],
        "torneo": r["tournament"],
        "local_id": [id_seleccion(x, mapa) for x in r["home_team"]],
        "visita_id": [id_seleccion(x, mapa) for x in r["away_team"]],
        "neutral": r["neutral"].astype(bool),
        "estado": np.where(jugado, "jugado", "pendiente"),
        "gl90": (gl - r["pr_l"]).astype("Int64"),
        "gv90": (gv - r["pr_v"]).astype("Int64"),
        "gl120": gl.where(prorroga), "gv120": gv.where(prorroga),
        "pen_l": np.nan, "pen_v": np.nan,
        "ganador_pen": [id_seleccion(x, mapa) if isinstance(x, str) else None for x in r["winner"]],
        "ciudad": r["city"],
        "pais_sede": [mapa[x].upper() if x in mapa else None for x in r["country"]],
        "fiable_90": (cubierto | (total == 0) | ~penales).to_numpy(),
        "fuente": "martj42",
    })
    df["competicion"] = df["torneo"].map(categoria)
    df["k_elo"] = df["competicion"].map(K_CATEGORIA).astype(int)
    df["temporada"] = df["fecha"].dt.year.astype(str)
    df["fase"] = None
    df["grupo"] = None
    df["jornada"] = np.nan
    df["pierna"] = 0
    df["id_partido"] = (df["fecha"].dt.strftime("%Y%m%d") + "-" + df["local_id"] + "-" + df["visita_id"])
    return df


# ---------------------------------------------------------------- openfootball/worldcup

_MESES = {m: i for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
_RE_FECHA = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\s+([A-Z][a-z]+)\s+(\d{1,2})\s*$")
_RE_GRUPO = re.compile(r"^Group\s+([A-L])\s*\|\s*(.+?)\s*$")
_RE_SECCION = re.compile(r"^▪\s*([^|]+?)\s*$")
_PREFIJO = r"^\s*(?:\((?P<num>\d+)\)\s*)?(?:\d{1,2}:\d{2}(?:\s*UTC[+-]\d{1,2})?\s+)?"
_RE_PARTIDO = re.compile(
    _PREFIJO + r"(?P<l>\S.*?)\s+(?P<m>\d+-\d+\s*(?:a\.e\.t\.?\s*)?(?:\([^)]*\))?(?:\s*,?\s*\d+-\d+\s*pen\.?)?)"
    r"\s+(?P<v>\S.*?)\s*@\s*(?P<sede>.+?)\s*$")
_RE_PENDIENTE = re.compile(_PREFIJO + r"(?P<l>\S.*?)\s+v\s+(?P<v>\S.*?)\s*@\s*(?P<sede>.+?)\s*$")
_RE_MARCADOR = re.compile(r"(\d+)-(\d+)\s*(a\.e\.t\.?)?\s*(?:\(([^)]*)\))?(?:\s*,?\s*(\d+)-(\d+)\s*pen)?")
PARTIDOS_MUNDIAL = {2018: 64, 2022: 64, 2026: 104}


def marcador(texto: str) -> dict:
    """'2-0 (1-0)' o '1-1 a.e.t. (1-1, 0-1), 3-4 pen.' → goles a 90', a 120 y penales."""
    m = _RE_MARCADOR.search(texto)
    if m is None:
        raise ValueError(f"marcador ilegible: {texto!r}")
    a, b = int(m.group(1)), int(m.group(2))
    out = dict(gl90=a, gv90=b, gl120=None, gv120=None, pen_l=None, pen_v=None)
    if m.group(3):  # tras prórroga: el primer par del paréntesis es el 90'
        if m.group(4) is None:
            raise ValueError(f"prórroga sin marcador a 90': {texto!r}")
        x, y = (int(t) for t in m.group(4).split(",")[0].strip().split("-"))
        out.update(gl90=x, gv90=y, gl120=a, gv120=b)
    if m.group(5):
        out.update(pen_l=int(m.group(5)), pen_v=int(m.group(6)))
    return out


def pais_sede(anio: int, sede: str) -> str:
    if anio in SEDE_UNICA:
        return SEDE_UNICA[anio]
    return next((p for c, p in CIUDADES_2026.items() if sede.startswith(c)), "USA")


def leer_mundial_txt(texto: str, anio: int) -> tuple[dict[str, list[str]], list[dict]]:
    """Un archivo cup.txt / cup_finals.txt de openfootball → (grupos, partidos con nombres fuente)."""
    grupos: dict[str, list[str]] = {}
    partidos: list[dict] = []
    fase, grupo, fecha = None, None, None
    for linea in texto.splitlines():
        linea = linea.split("##")[0].rstrip()
        if not linea.strip() or linea.lstrip().startswith("#") or linea.startswith("="):
            continue
        if m := _RE_GRUPO.match(linea):
            grupos[m.group(1)] = re.split(r"\s{2,}", m.group(2).strip())
        elif m := _RE_SECCION.match(linea):
            nombre = m.group(1).strip()
            if nombre.startswith("Group "):
                fase, grupo = "grupos", nombre.split()[1]
            elif nombre in FASES:
                fase, grupo = FASES[nombre], None
            else:
                raise ValueError(f"sección de openfootball desconocida: {nombre!r}")
        elif m := _RE_FECHA.match(linea):
            fecha = pd.Timestamp(anio, _MESES[m.group(1)[:3].lower()], int(m.group(2)))
        elif "@" in linea and (m := _RE_PARTIDO.match(linea) or _RE_PENDIENTE.match(linea)):
            d = marcador(m.group("m")) if "m" in m.re.groupindex else dict(
                gl90=None, gv90=None, gl120=None, gv120=None, pen_l=None, pen_v=None)
            sede = m.group("sede").strip()
            partidos.append(dict(num=int(m.group("num")) if m.group("num") else None, fase=fase,
                                 grupo=grupo, fecha=fecha, local=m.group("l").strip(),
                                 visita=m.group("v").strip(), sede=sede, pais_sede=pais_sede(anio, sede),
                                 estado="jugado" if d["gl90"] is not None else "pendiente", **d))
    return grupos, partidos


def leer_mundial(anio: int, mapa: dict[str, str], dir_: Path = RAW / "worldcup") -> tuple[dict, pd.DataFrame]:
    """Grupos ({letra: [ids]}) y partidos de un Mundial con ids FIFA, ordenados por fecha."""
    grupos, partidos = {}, []
    for f in ("cup.txt", "cup_finals.txt"):
        g, p = leer_mundial_txt((dir_ / MUNDIALES[anio] / f).read_text(encoding="utf-8"), anio)
        grupos.update(g)
        partidos += p
    if len(partidos) != PARTIDOS_MUNDIAL.get(anio, len(partidos)):
        raise ValueError(f"Mundial {anio}: se leyeron {len(partidos)} partidos, se esperaban {PARTIDOS_MUNDIAL[anio]}")
    faltan = sorted({n for x in partidos for n in (x["local"], x["visita"]) if n not in mapa}
                    | {n for v in grupos.values() for n in v if n not in mapa})
    if faltan:
        raise ValueError(f"Mundial {anio}: selecciones sin id en data/ref/selecciones.csv: {faltan}")
    df = pd.DataFrame(partidos)
    df["local_id"] = df["local"].map(mapa)
    df["visita_id"] = df["visita"].map(mapa)
    # el anfitrión que juega en su país va siempre como local (es el único con localía)
    giro = df["pais_sede"].str.lower() == df["visita_id"]
    for a, b in PARES:
        df.loc[giro, [a, b]] = df.loc[giro, [b, a]].to_numpy()
    df["neutral"] = df["pais_sede"].str.lower() != df["local_id"]
    df = df.sort_values(["fecha", "num"], na_position="last", kind="stable").reset_index(drop=True)
    return {k: [mapa[n] for n in v] for k, v in sorted(grupos.items())}, df


def fusionar_mundiales(df: pd.DataFrame, mapa: dict[str, str], dir_: Path = RAW / "worldcup") -> tuple[pd.DataFrame, list[str]]:
    """Copia fase, grupo, prórroga y penales de openfootball a los partidos de Mundial de martj42.

    Devuelve (df, discrepancias de marcador a 90'). El orden local/visita puede diferir entre
    fuentes: se empareja por fecha (±1 día) y par de selecciones, y se giran los goles si hace falta.
    """
    df = df.copy()
    problemas: list[str] = []
    for anio in MUNDIALES:
        _, wc = leer_mundial(anio, mapa, dir_)
        cand = df[(df["competicion"] == "MUN") & (df["fecha"].dt.year == anio)]
        idx = {}
        for i, f, l, v in zip(cand.index, cand["fecha"], cand["local_id"], cand["visita_id"]):
            idx.setdefault(frozenset((l, v)), []).append((f, i))
        for _, x in wc.iterrows():
            opciones = [(abs((f - x["fecha"]).days), i) for f, i in idx.get(frozenset((x["local_id"], x["visita_id"])), [])]
            opciones = [o for o in opciones if o[0] <= 1]
            if not opciones:
                problemas.append(f"{anio} {x['local_id']}-{x['visita_id']}: no está en martj42")
                continue
            i = min(opciones)[1]
            giro = df.at[i, "local_id"] != x["local_id"]
            a, b = ("gv90", "gl90") if giro else ("gl90", "gv90")
            if x["estado"] == "jugado" and (df.at[i, "gl90"], df.at[i, "gv90"]) != (x[a], x[b]):
                problemas.append(f"{anio} {df.at[i, 'id_partido']}: martj42 {df.at[i, 'gl90']}-{df.at[i, 'gv90']}"
                                 f" vs openfootball {x[a]}-{x[b]}")
            df.at[i, "fase"], df.at[i, "grupo"] = x["fase"], x["grupo"]
            for c in ("gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v"):
                v = x[GIRO[c] if giro else c]
                df.at[i, c] = v if v is not None and not pd.isna(v) else np.nan
            df.at[i, "fiable_90"] = True
            df.at[i, "fuente"] = "martj42+openfootball"
    return df, problemas


def construir(dir_: Path = RAW) -> tuple[pd.DataFrame, list[str]]:
    mapa = mapa_nombres()
    df = leer_martj42(dir_ / "martj42", mapa)
    df, problemas = fusionar_mundiales(df, mapa, dir_ / "worldcup")
    for c in ("gl90", "gv90"):
        df[c] = df[c].astype("Int64")
    cols = ["id_partido", "fecha", "competicion", "torneo", "temporada", "fase", "grupo", "jornada", "pierna",
            "local_id", "visita_id", "neutral", "estado", "gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v",
            "ganador_pen", "ciudad", "pais_sede", "k_elo", "fiable_90", "fuente"]
    df = df[cols].sort_values(["fecha", "id_partido"], kind="stable").reset_index(drop=True)
    # el mismo par puede jugar dos veces el mismo día en torneos menores: el id debe ser único
    dup = df.duplicated("id_partido", keep=False)
    df.loc[dup, "id_partido"] += "-" + df[dup].groupby("id_partido").cumcount().add(1).astype(str)
    return df, problemas


def main() -> None:
    descargar()
    df, problemas = construir()
    for p in problemas:
        print("AVISO", p)
    INTERIM.mkdir(parents=True, exist_ok=True)
    df.to_parquet(INTERIM / "internacional.parquet", index=False)
    fifa = ~df["local_id"].str.startswith("x-") & ~df["visita_id"].str.startswith("x-")
    print(f"→ data/interim/internacional.parquet  ({len(df)} partidos, {int(fifa.sum())} entre miembros FIFA, "
          f"{int((~df['fiable_90']).sum())} con 90' no fiable, {df['fecha'].min().date()} → {df['fecha'].max().date()})")


if __name__ == "__main__":
    main()
