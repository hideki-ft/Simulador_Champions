"""IDs canónicos de equipos — PLAN Fase 1.

Dos tablas versionadas en data/ref/:
    equipos.csv        id, nombre, pais, liga
    alias_equipos.csv  fuente, nombre_fuente, pais_fuente, id, revisar

`id` es un slug ASCII estable (p. ej. 'real-madrid'). Cada fuente (openfootball,
football-data.co.uk, ...) escribe los nombres a su manera; el alias los lleva al id.

Flujo para una fuente nueva o una temporada nueva:
    1. proponer(): para cada nombre sin alias busca un equipo existente del mismo país
       (clave normalizada igual → seguro; una contenida en la otra o parecido difuso ≥ 0.85
       → revisar=1). Si no hay candidato, crea un equipo nuevo.
    2. Revisión manual de las filas con revisar=1 en alias_equipos.csv (se corrige el id y
       se pone revisar=0).
    3. mapear() agrega local_id y visita_id; devuelve los nombres sin mapear (deben ser 0).
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from pathlib import Path

import pandas as pd

DIR_REF = Path(__file__).resolve().parents[3] / "data" / "ref"
RUTA_EQUIPOS = DIR_REF / "equipos.csv"
RUTA_ALIAS = DIR_REF / "alias_equipos.csv"

COLS_EQUIPOS = ["id", "nombre", "pais", "liga"]
COLS_ALIAS = ["fuente", "nombre_fuente", "pais_fuente", "id", "revisar"]

# Tokens que no distinguen clubes (forma jurídica, "club", artículos, etc.).
_RUIDO = {
    "fc", "cf", "ac", "as", "sc", "ssc", "ss", "afc", "club", "de", "del", "la", "le", "e",
    "fk", "sk", "nk", "gnk", "hnk", "kv", "krc", "rsc", "bsc", "if", "bk", "ff", "cd", "ca",
    "sl", "osc", "hsc", "kaa", "pfc", "rc", "us", "ogc", "vfb", "vfl", "tsg", "bv", "sv",
    "fotbal", "futbol", "futbal", "football", "calcio", "sad", "ud", "acf", "bc", "kf", "pae",
}
# Países cuyos clubes juegan en la liga de otro país (pais openfootball → liga).
# Clubes sueltos en otra liga (Cardiff, Swansea → ENG; Vaduz → SUI) se corrigen a mano en
# la columna liga de equipos.csv.
_LIGA_DE_PAIS = {"MCO": "FRA"}


_TRANSLIT = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ð": "d", "Ð": "D",
                           "ł": "l", "Ł": "L", "ß": "ss", "đ": "d", "Đ": "D", "þ": "th", "ı": "i"})


def clave(nombre: str) -> str:
    """Nombre normalizado: sin acentos, minúsculas, sin puntuación, sin ruido ni números."""
    s = unicodedata.normalize("NFKD", nombre.translate(_TRANSLIT)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9 ]", " ", s.lower())
    return " ".join(t for t in s.split() if t not in _RUIDO and not t.isdigit())


def slug(texto: str) -> str:
    return clave(texto).replace(" ", "-") or re.sub(r"\W+", "-", texto.lower()).strip("-")


def liga_de_pais(pais: str) -> str:
    return _LIGA_DE_PAIS.get(pais, pais)


def cargar_ref() -> tuple[pd.DataFrame, pd.DataFrame]:
    eq = pd.read_csv(RUTA_EQUIPOS, dtype=str) if RUTA_EQUIPOS.exists() else pd.DataFrame(columns=COLS_EQUIPOS)
    al = pd.read_csv(RUTA_ALIAS, dtype={"revisar": int}).astype({"nombre_fuente": str}) \
        if RUTA_ALIAS.exists() else pd.DataFrame(columns=COLS_ALIAS)
    return eq, al


def guardar_ref(eq: pd.DataFrame, al: pd.DataFrame) -> None:
    DIR_REF.mkdir(parents=True, exist_ok=True)
    eq.sort_values("id")[COLS_EQUIPOS].to_csv(RUTA_EQUIPOS, index=False)
    al.sort_values(["fuente", "id", "nombre_fuente"])[COLS_ALIAS].to_csv(RUTA_ALIAS, index=False)


def _candidato(nombre: str, pais: str, eq: pd.DataFrame, al: pd.DataFrame) -> tuple[str | None, int]:
    """(id, revisar) del equipo existente más parecido del mismo país, o (None, 0)."""
    k = set(clave(nombre).split())
    liga = liga_de_pais(pais)
    mismos = eq[eq["liga"] == liga]
    # nombres conocidos de cada id: su nombre canónico + todos sus alias
    conocidos: list[tuple[str, str]] = [(i, n) for i, n in zip(mismos["id"], mismos["nombre"])]
    conocidos += [(i, n) for i, n in zip(al["id"], al["nombre_fuente"]) if i in set(mismos["id"])]
    iguales = {i for i, n in conocidos if set(clave(n).split()) == k and k}
    if len(iguales) == 1:
        return iguales.pop(), 0
    contenidos = {i for i, n in conocidos if (kn := set(clave(n).split())) and k and (k <= kn or kn <= k)}
    if contenidos:
        return sorted(contenidos)[0], 1
    mejor, r_mejor = None, 0.0
    for i, n in conocidos:
        r = difflib.SequenceMatcher(None, clave(nombre), clave(n)).ratio()
        if r > r_mejor:
            mejor, r_mejor = i, r
    return (mejor, 1) if r_mejor >= 0.85 else (None, 0)


def proponer(nombres: pd.DataFrame, fuente: str,
             eq: pd.DataFrame, al: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Agrega alias (y equipos nuevos) para los nombres de `fuente` que no tienen alias.

    nombres: columnas nombre, pais. Se procesan del más reciente al más antiguo si viene
    la columna 'ultima_fecha' (el nombre canónico queda el más reciente).
    """
    eq, al = eq.copy(), al.copy()
    if "ultima_fecha" in nombres:
        nombres = nombres.sort_values("ultima_fecha", ascending=False)
    ya = set(zip(al.loc[al["fuente"] == fuente, "nombre_fuente"], al.loc[al["fuente"] == fuente, "pais_fuente"]))
    for nombre, pais in zip(nombres["nombre"], nombres["pais"]):
        if (nombre, pais) in ya:
            continue
        id_, revisar = _candidato(nombre, pais, eq, al)
        if id_ is None:
            id_ = slug(nombre)
            base, n = id_, 2
            while id_ in set(eq["id"]):
                id_, n = f"{base}-{n}", n + 1
            eq.loc[len(eq)] = [id_, nombre, pais, liga_de_pais(pais)]
        al.loc[len(al)] = [fuente, nombre, pais, id_, revisar]
        ya.add((nombre, pais))
    return eq, al


def proponer_por_temporadas(nombres: pd.DataFrame, fuente: str, eq: pd.DataFrame,
                            al: pd.DataFrame, ciclos_uefa: dict[str, set[int]],
                            umbral: float = 0.5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Alias para una fuente de ligas domésticas (nombres abreviados: 'Man United', 'Sp Lisbon').

    nombres: columnas nombre, liga, ciclos (set de años de inicio 1-jul de la fuente).
    ciclos_uefa: id → ciclos en que el equipo jugó UCL/UEL/UECL.

    Para cada liga, puntaje(nombre, id europeo) = parecido de la clave (difflib)
    + cobertura (fracción de los ciclos europeos del id, dentro del rango de la fuente,
    en los que el nombre juega la liga). Se asigna de mayor a menor puntaje, uno a uno.
    Clave idéntica → revisar=0; asignación por puntaje ≥ umbral → revisar=1; el resto son
    equipos nuevos (clubes sin partidos europeos), revisar=0.
    """
    eq, al = eq.copy(), al.copy()
    ya = set(zip(al.loc[al["fuente"] == fuente, "nombre_fuente"], al.loc[al["fuente"] == fuente, "pais_fuente"]))
    for liga, g in nombres.groupby("liga"):
        g = g[[(n, liga) not in ya for n in g["nombre"]]]
        rango = set().union(*g["ciclos"]) if len(g) else set()
        ids = [i for i in eq.loc[eq["liga"] == liga, "id"]
               if i not in set(al.loc[al["fuente"] == fuente, "id"]) and ciclos_uefa.get(i, set()) & rango]
        nombres_id = {i: [eq.set_index("id").at[i, "nombre"], *al.loc[al["id"] == i, "nombre_fuente"]] for i in ids}
        pares = []
        for n, cs in zip(g["nombre"], g["ciclos"]):
            for i in ids:
                eu = ciclos_uefa[i] & rango
                cobertura = len(eu & cs) / len(eu)
                igual = any(clave(x) == clave(n) for x in nombres_id[i])
                txt = max(difflib.SequenceMatcher(None, clave(n), clave(x)).ratio() for x in nombres_id[i])
                pares.append((2.0 if igual else txt + cobertura - 1.0, n, i, igual))
        usados_n, usados_i = set(), set()
        for punt, n, i, igual in sorted(pares, reverse=True):
            if n in usados_n or i in usados_i or punt < umbral:
                continue
            al.loc[len(al)] = [fuente, n, liga, i, 0 if igual else 1]
            usados_n.add(n)
            usados_i.add(i)
        for n in g["nombre"]:
            if n in usados_n:
                continue
            id_ = slug(n)
            base, k = id_, 2
            while id_ in set(eq["id"]):
                id_, k = f"{base}-{k}", k + 1
            eq.loc[len(eq)] = [id_, n, liga, liga]
            al.loc[len(al)] = [fuente, n, liga, id_, 0]
    return eq, al


def mapear(partidos: pd.DataFrame, fuente: str, al: pd.DataFrame,
           col_local: str = "local", col_visita: str = "visita",
           col_pais: str | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Agrega local_id y visita_id. Devuelve (partidos, nombres sin alias).

    Con col_pais (p. ej. 'competicion' en ligas) se busca por (nombre, país/liga).
    """
    a = al[al["fuente"] == fuente]
    out = partidos.copy()
    if col_pais is None:
        m = dict(zip(a["nombre_fuente"], a["id"]))
        out["local_id"] = out[col_local].map(m)
        out["visita_id"] = out[col_visita].map(m)
    else:
        m = dict(zip(zip(a["nombre_fuente"], a["pais_fuente"]), a["id"]))
        out["local_id"] = [m.get(k) for k in zip(out[col_local], out[col_pais])]
        out["visita_id"] = [m.get(k) for k in zip(out[col_visita], out[col_pais])]
    sin = sorted(set(out.loc[out["local_id"].isna(), col_local]) | set(out.loc[out["visita_id"].isna(), col_visita]))
    return out, sin


def nombres_openfootball(df: pd.DataFrame) -> pd.DataFrame:
    """(nombre, pais, ultima_fecha) únicos de un DataFrame de ingesta/openfootball."""
    a = df[["local", "pais_local", "fecha"]].set_axis(["nombre", "pais", "fecha"], axis=1)
    b = df[["visita", "pais_visita", "fecha"]].set_axis(["nombre", "pais", "fecha"], axis=1)
    return (pd.concat([a, b]).groupby(["nombre", "pais"], as_index=False)["fecha"].max()
            .rename(columns={"fecha": "ultima_fecha"}))


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Propone alias de equipos para openfootball")
    ap.add_argument("--partidos", type=Path, default=Path("../data/interim/openfootball.parquet"))
    a = ap.parse_args()
    eq, al = cargar_ref()
    eq, al = proponer(nombres_openfootball(pd.read_parquet(a.partidos)), "openfootball", eq, al)
    guardar_ref(eq, al)
    dud = al[al["revisar"] == 1]
    print(f"{len(eq)} equipos, {len(al)} alias, {len(dud)} para revisar")
    print(dud.to_string(index=False))
