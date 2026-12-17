"""Elo propio de clubes — MODELO §2 (Etapa 0).

Idea: cada equipo tiene un número R. Antes del partido se calcula la probabilidad
"esperada" de ganar; después, el rating se mueve en proporción a la sorpresa.

    E_i = 1 / (1 + 10^(−(R_i − R_j + HFA·(1−n)) / s))      (n = 1 si sede neutral)
    R_i ← R_i + K · G · (S_i − E_i)                         S_i ∈ {1, 0.5, 0} con el 90'
    G   = sqrt(max(1, |x − y|))
    Entre temporadas: R ← (1 − r)·R + r·media_liga
    Recién llegados a una liga: media de los descendidos de esa liga
                                (tope 1400 si la liga tiene < 30 partidos internacionales)

El visitante recibe exactamente −ΔR del local: Σ cambios por partido = 0.
Todos los valores numéricos son puntos de partida **[calibrar]** (PLAN Fase 2, split tuning).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

UEFA = ("UCL", "UEL", "UECL", "UCL_Q", "UEL_Q", "UECL_Q")


@dataclass(frozen=True)
class ParamsElo:
    """Parámetros del Elo de clubes (MODELO §2). [calibrar] salvo s."""

    s: float = 400.0
    k_liga: float = 20.0
    k_uefa: float = 25.0           # MODELO: 25–30 [calibrar]
    hfa: float = 70.0
    regresion: float = 0.20        # R ← 0.80·R + 0.20·media_liga
    r_inicial: float = 1500.0      # no está en MODELO: valor estándar; lo diluye el burn-in
    tope_liga_chica: float = 1400.0
    min_partidos_intl: int = 30


def esperado(r_i: float, r_j: float, neutral: bool, p: ParamsElo) -> float:
    """E_i = 1 / (1 + 10^(−(R_i − R_j + HFA·(1−n)) / s)), i = local."""
    dif = r_i - r_j + (0.0 if neutral else p.hfa)
    return 1.0 / (1.0 + 10.0 ** (-dif / p.s))


def delta(r_i: float, r_j: float, x: int, y: int, neutral: bool, k: float, p: ParamsElo) -> float:
    """Cambio del local: K · G · (S − E), G = sqrt(max(1, |x − y|)). El visitante recibe −delta."""
    s_i = 1.0 if x > y else (0.5 if x == y else 0.0)
    g = math.sqrt(max(1, abs(x - y)))
    return k * g * (s_i - esperado(r_i, r_j, neutral, p))


@dataclass
class EstadoElo:
    """Ratings vigentes + lo necesario para las reglas de temporada y recién llegados."""

    r: dict[str, float] = field(default_factory=dict)
    liga_de: dict[str, str] = field(default_factory=dict)       # liga doméstica vigente
    intl_por_liga: dict[str, int] = field(default_factory=dict)  # partidos UEFA jugados


def calcular(partidos: pd.DataFrame, liga_equipo: dict[str, str] | None = None,
             p: ParamsElo = ParamsElo()) -> tuple[pd.DataFrame, EstadoElo]:
    """Recorre los partidos en orden cronológico y devuelve (historial, estado final).

    partidos: columnas fecha, temporada, competicion, local_id, visita_id, gl90, gv90,
              neutral, estado. competicion = código de liga doméstica (p. ej. 'ENG') o UEFA.
    liga_equipo: liga de respaldo para equipos sin partidos domésticos (p. ej. por país).

    historial: una fila por equipo y partido con elo_pre y elo_post (para consultas
    "as-of" sin fuga: el Elo al origen t es el último elo_post con fecha < t). La regresión
    entre temporadas va como fila competicion='REGRESION' el día antes del primer partido.

    Frontera de temporada para la regresión: global, el 1 de julio (ciclo()). Las ligas de
    año calendario (NOR, SWE, IRL, ...) se regresionan a mitad de su temporada: es una
    aproximación aceptada para no tener una frontera por liga.
    """
    liga_equipo = liga_equipo or {}
    df = partidos[partidos["estado"].eq("jugado")].sort_values("fecha", kind="stable")
    plantillas = _plantillas(df)  # (liga, temporada) → equipos
    primera = ciclo(df["fecha"].iloc[0]) if len(df) else None
    est = EstadoElo()
    ciclo_actual = None
    filas: list[tuple] = []

    for fila in df.itertuples(index=False):
        c = ciclo(fila.fecha)
        if c != ciclo_actual:
            if ciclo_actual is not None:
                antes = dict(est.r)
                _regresar(est, p)
                dia = fila.fecha - pd.Timedelta(days=1)
                filas.extend((dia, eq, antes[eq], est.r[eq], "REGRESION")
                             for eq in est.r if est.r[eq] != antes[eq])
            ciclo_actual = c
        dom = fila.competicion not in UEFA
        for eq in (fila.local_id, fila.visita_id):
            liga = fila.competicion if dom else est.liga_de.get(eq, liga_equipo.get(eq))
            if eq not in est.r:
                est.r[eq] = (p.r_inicial if c == primera
                             else _inicial(est, liga, fila.temporada, plantillas, p))
            if dom:
                est.liga_de[eq] = fila.competicion
            elif liga is not None:
                est.liga_de.setdefault(eq, liga)
        if not dom:
            for eq in (fila.local_id, fila.visita_id):
                liga = est.liga_de.get(eq)
                if liga is not None:
                    est.intl_por_liga[liga] = est.intl_por_liga.get(liga, 0) + 1

        r_l, r_v = est.r[fila.local_id], est.r[fila.visita_id]
        k = p.k_liga if dom else p.k_uefa
        d = delta(r_l, r_v, int(fila.gl90), int(fila.gv90), bool(fila.neutral), k, p)
        est.r[fila.local_id] = r_l + d
        est.r[fila.visita_id] = r_v - d
        filas.append((fila.fecha, fila.local_id, r_l, r_l + d, fila.competicion))
        filas.append((fila.fecha, fila.visita_id, r_v, r_v - d, fila.competicion))

    hist = pd.DataFrame(filas, columns=["fecha", "equipo", "elo_pre", "elo_post", "competicion"])
    return hist, est


# Un equipo es de la plantilla de (liga, temporada) si jugó al menos esta fracción de los partidos
# del que más jugó. Separa a los de la liga regular (≥ 84 % del máximo en los datos) de los de
# segunda división que solo aparecen en el playoff de promoción de fin de temporada (2 a 4
# partidos, ≤ 21 % del máximo). Relativo y no absoluto para que sirva con la temporada en curso.
FRACCION_PLANTILLA = 0.25


def _plantillas(df: pd.DataFrame) -> dict[tuple[str, str], set[str]]:
    """Equipos de cada (liga, temporada) según los partidos domésticos de la liga regular.

    Es información pública al inicio de la temporada (el fixture), no un resultado: no fuga.
    Los que solo juegan el playoff de promoción quedan fuera: ese playoff se juega al FINAL de la
    temporada, así que contarlos haría que un descendido que vuelve a jugar ese playoff no cuente
    como descendido para el Elo inicial del recién llegado (fuga hacia adelante; auditoría
    2026-12-17). Test: test_plantilla_sin_equipos_de_playoff_no_mira_hacia_adelante.
    """
    dom = df[~df["competicion"].isin(UEFA)]
    out: dict[tuple[str, str], set[str]] = {}
    for (liga, temp), g in dom.groupby(["competicion", "temporada"]):
        n = pd.concat([g["local_id"], g["visita_id"]]).value_counts()
        out[(liga, temp)] = set(n.index[n >= FRACCION_PLANTILLA * n.max()])
    return out


def ciclo(fecha) -> int:
    """Año de inicio del ciclo 1-jul → 30-jun que contiene `fecha`."""
    f = pd.Timestamp(fecha)
    return f.year if f.month >= 7 else f.year - 1


def _temporada_previa(temp: str) -> str:
    """'2016-17' → '2015-16'; '2016' (ligas de año calendario) → '2015'."""
    a = int(temp[:4]) - 1
    return str(a) if len(temp) == 4 else f"{a}-{str(a + 1)[-2:]}"


def _inicial(est: EstadoElo, liga: str | None, temp: str,
             plantillas: dict[tuple[str, str], set[str]], p: ParamsElo) -> float:
    """Rating de un equipo que aparece por primera vez (MODELO §2, 'Recién llegados').

    Solo desde la segunda temporada de los datos: en la primera todos arrancan en
    r_inicial (si no, el tope de liga chica se aplicaría a todos, porque ninguna liga
    tiene aún partidos internacionales).
    """
    r0 = p.r_inicial
    if liga is not None:
        previa = plantillas.get((liga, _temporada_previa(temp)), set())
        actual = plantillas.get((liga, temp), set())
        descendidos = [est.r[e] for e in previa - actual if e in est.r]
        if descendidos:
            r0 = sum(descendidos) / len(descendidos)
        if est.intl_por_liga.get(liga, 0) < p.min_partidos_intl:
            r0 = min(r0, p.tope_liga_chica)
    return r0


def _regresar(est: EstadoElo, p: ParamsElo) -> None:
    """R ← (1 − r)·R + r·media_liga, con la media de la liga antes de regresar."""
    por_liga: dict[str, list[float]] = {}
    for eq, liga in est.liga_de.items():
        por_liga.setdefault(liga, []).append(est.r[eq])
    medias = {l: sum(v) / len(v) for l, v in por_liga.items()}
    for eq in est.r:
        liga = est.liga_de.get(eq)
        if liga is not None:
            est.r[eq] = (1 - p.regresion) * est.r[eq] + p.regresion * medias[liga]


def elo_en(hist: pd.DataFrame, fecha) -> dict[str, float]:
    """Elo congelado al origen: último elo_post de cada equipo con fecha < `fecha` (sin fuga)."""
    h = hist[hist["fecha"] < pd.Timestamp(fecha)]
    return h.groupby("equipo")["elo_post"].last().to_dict()


def exportar_json(hist: pd.DataFrame, equipos: pd.DataFrame, ruta, fecha_corte,
                  dias_activo: int = 400) -> dict:
    """public/data/elo.json: Elo al corte de los equipos con partidos en los últimos
    `dias_activo` días. Artefacto propio derivado (CLAUDE.md regla 5)."""
    import json

    corte = pd.Timestamp(fecha_corte)
    h = hist[hist["fecha"] < corte]
    ultimo = h[h["competicion"] != "REGRESION"].groupby("equipo")["fecha"].max()
    activos = ultimo[ultimo >= corte - pd.Timedelta(days=dias_activo)].index
    r = elo_en(h, corte)
    info = equipos.set_index("id")
    salida = {
        "version": "2.0.0", "fecha_corte": corte.date().isoformat(),
        "parametros": ParamsElo().__dict__,
        "equipos": {i: {"nombre": info.at[i, "nombre"], "liga": info.at[i, "liga"], "elo": round(r[i], 1)}
                    for i in sorted(activos, key=lambda i: -r[i])},
    }
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
    return salida


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from simchamp.normalizar.equipos import cargar_ref

    ap = argparse.ArgumentParser(description="Elo de clubes → elo_diario.parquet y public/data/elo.json")
    ap.add_argument("--partidos", type=Path, default=Path("../data/interim/partidos.parquet"))
    ap.add_argument("--salida", type=Path, default=Path("../data/interim/elo_diario.parquet"))
    ap.add_argument("--json", type=Path, default=Path("../public/data/elo.json"))
    ap.add_argument("--corte", default=None, help="AAAA-MM-DD (por defecto, hoy)")
    ap.add_argument("--k-liga", type=float, default=ParamsElo.k_liga)
    ap.add_argument("--k-uefa", type=float, default=ParamsElo.k_uefa)
    ap.add_argument("--sin-json", action="store_true", help="solo el parquet (variantes de K para la ablación)")
    a = ap.parse_args()
    eq, _ = cargar_ref()
    pe = ParamsElo(k_liga=a.k_liga, k_uefa=a.k_uefa)
    hist, _ = calcular(pd.read_parquet(a.partidos), liga_equipo=dict(zip(eq["id"], eq["liga"])), p=pe)
    hist.to_parquet(a.salida, index=False)
    if a.sin_json:
        print(f"{len(hist)} filas (K liga {pe.k_liga:g}, K UEFA {pe.k_uefa:g}) → {a.salida}")
        raise SystemExit(0)
    corte = a.corte or pd.Timestamp.today().date().isoformat()
    s = exportar_json(hist, eq, a.json, corte)
    print(f"{len(hist)} filas → {a.salida}; {len(s['equipos'])} equipos activos → {a.json}")
    for i, (k, v) in enumerate(s["equipos"].items()):
        if i == 15:
            break
        print(f"  {k:24s} {v['liga']}  {v['elo']:7.1f}")
