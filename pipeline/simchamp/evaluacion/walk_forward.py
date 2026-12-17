"""Walk-forward fuera de muestra — MODELO §8 · PLAN Fase 2.

Para cada origen t (lunes 00:00 de cada semana del split que tiene partidos UCL):

    entrenamiento(t) = partidos jugados con fecha < t               (nada del futuro)
    objetivo(t)      = partidos jugados con t ≤ fecha < t + 7 días   (UCL; ligas como secundario)
    Elo(t)           = último elo_post de cada equipo con fecha < t  (congelado en el origen)
    predictor        = modelo.ajustar(entrenamiento(t), t, ctx)
    pred             = predictor(objetivo(t)) → p_L, p_E, p_V, λ_L, λ_V

El predictor recibe los partidos objetivo SIN goles ni estado (solo identificación, sede y
cuotas, que existen antes del pitazo), así que no puede mirar el resultado.

Splits (MODELO §8): tuning UCL 2016-17 → 2020-21 (para elegir hiperparámetros) y holdout
UCL 2021-22 → 2025-26 (se corre una vez al cerrar cada fase; exige --confirmar-holdout y el árbol
limpio fuera de docs/, y queda registrado en docs/holdout_log.md).

Uso:
    python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning [--param ventana_dias=730]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

import numpy as np
import pandas as pd

from simchamp.evaluacion import metricas

RAIZ = Path(__file__).resolve().parents[3]
INTERIM = RAIZ / "data" / "interim"
DIR_PREDS = INTERIM / "preds"
LOG_HOLDOUT = RAIZ / "docs" / "holdout_log.md"

SPLITS: dict[str, list[str]] = {
    "tuning": ["2016-17", "2017-18", "2018-19", "2019-20", "2020-21"],
    "holdout": ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"],
}
# Columnas que el predictor puede ver del partido objetivo (todo lo conocido antes del pitazo).
COLS_OBJETIVO = ["id_partido", "fecha", "competicion", "temporada", "fase", "jornada", "pierna",
                 "local_id", "visita_id", "neutral", "cuota_l", "cuota_e", "cuota_v",
                 "cuota_over25", "cuota_under25", "casa_cuota"]
COLS_PRED = ["p_l", "p_e", "p_v", "lambda_l", "lambda_v"]
COLS_EXTRA = ["rho"]  # opcionales: se guardan si el predictor las devuelve (p. ej. ρ̂ para el mercado)
UEFA = ("UCL", "UEL", "UECL", "UCL_Q", "UEL_Q", "UECL_Q")


@dataclass
class Contexto:
    """Información auxiliar congelable en el origen (Elo, liga de cada equipo)."""

    elo_hist: pd.DataFrame | None = None
    liga_equipo: dict[str, str] = field(default_factory=dict)
    _cache_elo: dict = field(default_factory=dict, repr=False)
    _elo_pre: pd.Series | None = field(default=None, repr=False)

    def elo(self, origen) -> dict[str, float]:
        """Elo de cada equipo al origen: último elo_post con fecha < origen (sin fuga)."""
        t = pd.Timestamp(origen)
        if t not in self._cache_elo:
            if self.elo_hist is None:
                self._cache_elo[t] = {}
            else:
                h = self.elo_hist[self.elo_hist["fecha"] < t]
                self._cache_elo[t] = h.groupby("equipo")["elo_post"].last().to_dict()
        return self._cache_elo[t]

    def elo_previo(self, partidos: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Elo de local y visita JUSTO ANTES de cada partido (elo_pre de esa fila del historial).

        Es lo que se sabía antes del pitazo (incluye la regresión de temporada), así que usarlo para
        entrenar no filtra nada: el partido k solo ve partidos anteriores a k. Clave (fecha, equipo,
        competición); un equipo sin fila (no debería pasar en partidos jugados) queda en NaN.
        """
        if self.elo_hist is None:
            raise ValueError("el contexto no tiene historial de Elo")
        if self._elo_pre is None:
            h = self.elo_hist[self.elo_hist["competicion"] != "REGRESION"]
            h = h.drop_duplicates(["fecha", "equipo", "competicion"])
            self._elo_pre = pd.Series(h["elo_pre"].to_numpy(),
                                      index=pd.MultiIndex.from_arrays([h["fecha"], h["equipo"], h["competicion"]]))

        def buscar(col: str) -> np.ndarray:
            idx = pd.MultiIndex.from_arrays([partidos["fecha"], partidos[col], partidos["competicion"]])
            return self._elo_pre.reindex(idx).to_numpy(dtype=float)

        return buscar("local_id"), buscar("visita_id")


def cargar_elo_hist(nombre: str = "elo_diario") -> pd.DataFrame:
    """Historial de Elo de data/interim/<nombre>.parquet (variantes de K: elo_diario_k30, ...)."""
    return pd.read_parquet(INTERIM / f"{nombre}.parquet")


Predictor = Callable[[pd.DataFrame], pd.DataFrame]


class Modelo(Protocol):
    nombre: str

    def config(self) -> dict: ...

    def ajustar(self, train: pd.DataFrame, origen: pd.Timestamp, ctx: Contexto) -> Predictor: ...


def jugados(partidos: pd.DataFrame) -> pd.DataFrame:
    """Partidos con resultado a 90' válido (excluye pendientes, adjudicados y cancelados)."""
    return partidos[(partidos["estado"] == "jugado") & partidos["gl90"].notna()
                    & partidos["gv90"].notna()]


def origenes(partidos: pd.DataFrame, temporadas: list[str]) -> list[pd.Timestamp]:
    """Un origen por semana con partidos UCL del split: el lunes 00:00 de esa semana."""
    u = jugados(partidos)
    u = u[(u["competicion"] == "UCL") & u["temporada"].isin(temporadas)]
    lunes = (u["fecha"] - pd.to_timedelta(u["fecha"].dt.day_of_week, unit="D")).dt.normalize()
    return sorted(pd.Timestamp(x) for x in lunes.unique())


def correr(modelo: Modelo, partidos: pd.DataFrame, temporadas: list[str], ctx: Contexto,
           solo_ucl: bool = False, verbose: bool = True) -> pd.DataFrame:
    """Walk-forward completo. Devuelve una fila por partido objetivo con predicción y resultado."""
    base = jugados(partidos).sort_values(["fecha", "id_partido"]).reset_index(drop=True)
    salida = []
    lista = origenes(partidos, temporadas)
    t0 = time.time()
    for i, t in enumerate(lista):
        train = base[base["fecha"] < t]
        obj = base[(base["fecha"] >= t) & (base["fecha"] < t + pd.Timedelta(days=7))]
        if solo_ucl:
            obj = obj[obj["competicion"] == "UCL"]
        if obj.empty:
            continue
        predictor = modelo.ajustar(train, t, ctx)
        pred = predictor(obj[COLS_OBJETIVO].copy())
        faltan = [c for c in COLS_PRED if c not in pred.columns]
        if faltan:
            raise ValueError(f"el predictor no devolvió {faltan}")
        fila = obj[["id_partido", "fecha", "competicion", "temporada", "fase", "pierna",
                    "local_id", "visita_id", "neutral", "gl90", "gv90"]].copy()
        fila.insert(1, "origen", t)
        for c in COLS_PRED + [c for c in COLS_EXTRA if c in pred.columns]:
            fila[c] = np.asarray(pred[c], dtype=float)
        salida.append(fila)
        if verbose and (i % 10 == 0 or i == len(lista) - 1):
            print(f"  origen {i + 1}/{len(lista)} {t.date()}  ({time.time() - t0:.0f} s)", flush=True)
    df = pd.concat(salida, ignore_index=True)
    df["gl90"] = df["gl90"].astype(int)
    df["gv90"] = df["gv90"].astype(int)
    df["resultado"] = metricas.resultado(df["gl90"], df["gv90"])
    return df


def contexto_por_defecto() -> Contexto:
    """Elo diario (Fase 1) y liga de cada equipo desde data/ref/equipos.csv."""
    hist = pd.read_parquet(INTERIM / "elo_diario.parquet")
    eq = pd.read_csv(RAIZ / "data" / "ref" / "equipos.csv", dtype=str)
    return Contexto(elo_hist=hist, liga_equipo=dict(zip(eq["id"], eq["liga"])))


def cargar_modelo(nombre: str, **params):
    """Registro de modelos (import perezoso para no cargar lo que no se usa)."""
    if nombre == "maher":
        from simchamp.modelos.maher import Maher
        return Maher(**params)
    if nombre == "motor_v1":
        from simchamp.modelos.motor_v1 import MotorV1
        return MotorV1(**params)
    if nombre == "mercado":
        from simchamp.modelos.mercado import Mercado
        return Mercado(**params)
    if nombre == "dixon_coles":
        from simchamp.modelos.dixon_coles import DixonColes
        return DixonColes(**params)
    raise ValueError(f"modelo desconocido: {nombre}")


def _valor(v: str):
    for f in (int, float):
        try:
            return f(v)
        except ValueError:
            pass
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    return v


def commit_actual() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True,
                             text=True, check=True).stdout.strip()
        sucio = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=RAIZ,
                               capture_output=True, text=True).stdout.strip()
        return sha + ("+cambios" if sucio else "")
    except Exception:
        return "desconocido"


def cambios_sin_commit() -> list[str]:
    """Archivos versionados con cambios sin commit, fuera de docs/ (código, datos de referencia)."""
    try:
        out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", ".",
                              ":(exclude)docs"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    except Exception:  # sin git (copia suelta): no hay commit que registrar ni árbol que revisar
        return []
    return [linea[3:] for linea in out.splitlines() if linea.strip()]


def exigir_arbol_limpio() -> None:
    """El holdout se corre solo con el código commiteado, para que el commit que queda en
    docs/holdout_log.md reproduzca la corrida (auditoría 2026-12-17, hallazgo (c)2). docs/ queda
    fuera porque la propia corrida escribe ahí y no cambia ningún número."""
    sucios = cambios_sin_commit()
    if sucios:
        raise SystemExit("El holdout se corre con el árbol limpio (fuera de docs/). Haz commit de: "
                         + ", ".join(sucios[:5]) + (" …" if len(sucios) > 5 else ""))


def etiqueta(nombre: str, params: dict) -> str:
    return nombre + "".join(f"__{k}={v}" for k, v in sorted(params.items()))


def ruta_preds(etq: str, split: str) -> Path:
    return DIR_PREDS / f"preds_{etq}_{split}.parquet"


def guardar(df: pd.DataFrame, ruta: Path, meta: dict) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla = pa.Table.from_pandas(df, preserve_index=False)
    md = dict(tabla.schema.metadata or {})
    md[b"simchamp"] = json.dumps(meta, ensure_ascii=False).encode()
    pq.write_table(tabla.replace_schema_metadata(md), ruta)


def leer_meta(ruta: Path) -> dict:
    import pyarrow.parquet as pq

    md = pq.read_schema(ruta).metadata or {}
    return json.loads(md.get(b"simchamp", b"{}"))


def registrar_holdout(meta: dict, res: dict) -> None:
    """Cada corrida sobre el holdout deja una línea (auditoría: el holdout no se usa para tunear)."""
    nuevo = not LOG_HOLDOUT.exists()
    with open(LOG_HOLDOUT, "a", encoding="utf-8") as f:
        if nuevo:
            f.write("# Registro de corridas sobre el holdout (UCL 2021-22 → 2025-26)\n\n"
                    "Cada vez que un modelo se evalúa en el holdout queda una línea aquí. Los\n"
                    "hiperparámetros se eligen SOLO con el split de tuning; esta tabla permite\n"
                    "auditarlo (fecha y commit de cada corrida).\n\n"
                    "| fecha | etiqueta | commit | n UCL | RPS UCL | nota |\n|---|---|---|---|---|---|\n")
        f.write(f"| {meta['fecha_corrida']} | `{meta['etiqueta']}` | {meta['commit']} | "
                f"{res.get('n', '')} | {res.get('rps', float('nan')):.4f} | {meta.get('nota', '')} |\n")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--split", choices=list(SPLITS), required=True)
    ap.add_argument("--param", action="append", default=[], help="clave=valor (repetible)")
    ap.add_argument("--etiqueta", default=None)
    ap.add_argument("--solo-ucl", action="store_true", help="predecir solo partidos UCL")
    ap.add_argument("--confirmar-holdout", action="store_true")
    ap.add_argument("--nota", default="")
    a = ap.parse_args(argv)

    if a.split == "holdout" and not a.confirmar_holdout:
        raise SystemExit("El holdout se toca solo al cerrar una fase: agrega --confirmar-holdout.")
    if a.split == "holdout":
        exigir_arbol_limpio()
    params = {k: _valor(v) for k, v in (p.split("=", 1) for p in a.param)}
    modelo = cargar_modelo(a.modelo, **params)
    etq = a.etiqueta or etiqueta(a.modelo, params)
    partidos = pd.read_parquet(INTERIM / "partidos.parquet")
    ctx = contexto_por_defecto()
    print(f"walk-forward {etq} · split {a.split}")
    t0 = time.time()
    df = correr(modelo, partidos, SPLITS[a.split], ctx, solo_ucl=a.solo_ucl)
    meta = dict(etiqueta=etq, modelo=a.modelo, params=params, config=modelo.config(), split=a.split,
                commit=commit_actual(), fecha_corrida=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
                segundos=round(time.time() - t0, 1), nota=a.nota,
                comando="python -m simchamp.evaluacion.walk_forward " + " ".join(argv or __import__("sys").argv[1:]))
    ruta = ruta_preds(etq, a.split)
    guardar(df, ruta, meta)
    ucl = df[df["competicion"] == "UCL"]
    res = metricas.resumen(ucl[["p_l", "p_e", "p_v"]].to_numpy(), ucl["resultado"].to_numpy()) \
        if len(ucl) and ucl["p_l"].notna().all() else {"n": len(ucl), "rps": float("nan")}
    if a.split == "holdout":
        registrar_holdout(meta, res)
    print(f"→ {ruta.relative_to(RAIZ)}  ({len(df)} partidos, {meta['segundos']} s)")
    if res.get("rps") == res.get("rps"):
        print(f"  UCL n={res['n']}  RPS={res['rps']:.4f} [{res['rps_lo']:.4f}, {res['rps_hi']:.4f}]"
              f"  log-loss={res['log_loss']:.4f}  Brier={res['brier']:.4f}")


if __name__ == "__main__":
    main()
