"""Pipeline de actualización completo — PLAN Fase 5. Lo corre `.github/workflows/actualizar.yml`.

    ingesta → alias de equipos nuevos → partidos → Elo → calendario → params (Dixon-Coles + mercado) → forma
    → simulación JS (`node motor/cli/simular.mjs`) → public/data/*.json

Uso (desde pipeline/):
    python -m simchamp.actualizar [--n-torneos 10000] [--semilla 2026] [--desde PASO] [--hasta PASO]

Las keys se leen del entorno (FOOTBALL_DATA_ORG_KEY, ODDS_API_KEY, ODDSPAPI_KEY) y nunca se escriben
en archivos (CLAUDE.md regla 4). Los crudos quedan en data/raw (caché de Actions, nunca en commits).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

PIPELINE = Path(__file__).resolve().parents[1]
RAIZ = PIPELINE.parent
INTERIM = RAIZ / "data" / "interim"
PUBLIC = RAIZ / "public" / "data"
PASOS = ["ingesta", "alias", "partidos", "elo", "calendario", "params", "forma", "simulacion"]


def temporada_actual(hoy: date) -> int:
    """Año de inicio de la temporada europea en curso (frontera el 1 de julio)."""
    return hoy.year if hoy.month >= 7 else hoy.year - 1


def etiqueta_temporada(t: int) -> str:
    return f"{t}-{str(t + 1)[2:]}"


def _py(*args: str) -> None:
    print(f"$ python {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, *args], cwd=PIPELINE, check=True)


def paso_ingesta(t: int, hoy: date) -> None:
    _py("-m", "simchamp.ingesta.openfootball")
    _py("-m", "simchamp.ingesta.football_data_couk", "--hasta", str(t))
    _py("-m", "simchamp.ingesta.football_data_org", "--temporada", str(t), "--refrescar-horas", "1")


def paso_alias(t: int, hoy: date) -> list[str]:
    """Propone alias para nombres nuevos (equipos ascendidos, debutantes en la UCL) para que el
    pipeline no se caiga; los dudosos quedan con revisar = 1 y se avisan en el resumen."""
    from simchamp.normalizar import equipos

    eq, al = equipos.cargar_ref()
    n0 = len(al)
    of = pd.read_parquet(INTERIM / "openfootball.parquet")
    eq, al = equipos.proponer(equipos.nombres_openfootball(of), "openfootball", eq, al)
    org = pd.read_parquet(INTERIM / f"football_data_org_cl_{t}.parquet")
    n_org = pd.concat([org[["local", "pais_local"]].set_axis(["nombre", "pais"], axis=1),
                       org[["visita", "pais_visita"]].set_axis(["nombre", "pais"], axis=1)]).drop_duplicates()
    eq, al = equipos.proponer(n_org, "football_data_org", eq, al)
    couk = pd.read_parquet(INTERIM / "football_data_couk.parquet")
    n_couk = pd.concat([couk[["local", "competicion"]].set_axis(["nombre", "pais"], axis=1),
                        couk[["visita", "competicion"]].set_axis(["nombre", "pais"], axis=1)]).drop_duplicates()
    eq, al = equipos.proponer(n_couk, "football_data_couk", eq, al)
    nuevos = al.iloc[n0:]
    if len(nuevos):
        equipos.guardar_ref(eq, al)
    avisos = [f"{r.fuente}: «{r.nombre_fuente}» ({r.pais_fuente}) → {r.id}" + (" (REVISAR)" if r.revisar else "")
              for r in nuevos.itertuples()]
    print(f"alias nuevos: {len(avisos)}")
    for a in avisos:
        print("  " + a)
    return avisos


def paso_partidos(t: int, hoy: date) -> None:
    _py("-m", "simchamp.normalizar.partidos", "--cl-actual", f"../data/interim/football_data_org_cl_{t}.parquet")


def paso_elo(t: int, hoy: date) -> None:
    _py("-m", "simchamp.ratings.elo", "--corte", hoy.isoformat())


def paso_calendario(t: int, hoy: date) -> None:
    _py("-m", "simchamp.exportar.calendario", "--temporada", etiqueta_temporada(t))


def paso_params(t: int, hoy: date) -> None:
    """Dixon-Coles final (+ mercado si hay cuotas) → params_ucl.json. Si el exportador de la Fase 3
    todavía no existe, se usan los params provisionales (quedan marcados provisional = true)."""
    if importlib.util.find_spec("simchamp.exportar.params") is not None:
        _py("-m", "simchamp.exportar.params", "--corte", hoy.isoformat())
    else:
        print("AVISO: simchamp.exportar.params no existe; params PROVISIONALES", flush=True)
        _py("-m", "simchamp.exportar.params_prueba", "--corte", hoy.isoformat(),
            "--salida", str(PUBLIC / "params_ucl.json"))


def paso_forma(t: int, hoy: date) -> None:
    """Últimos 5 resultados de cada equipo de los params → forma.json (ficha de Mundial Fighter)."""
    _py("-m", "simchamp.exportar.forma")


def paso_simulacion(t: int, hoy: date, n: int, semilla: int) -> None:
    cmd = ["node", "motor/cli/simular.mjs", "--params", "public/data/params_ucl.json",
           "--calendario", "public/data/calendario_ucl.json", "--n", str(n), "--semilla", str(semilla),
           "--salida", "public/data/probabilidades_ucl.json"]
    print("$ " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=RAIZ, check=True)


def resumen(avisos: list[str]) -> str:
    """Resumen en Markdown (va a $GITHUB_STEP_SUMMARY en Actions)."""
    lineas = ["## Actualización del Simulador Champions", ""]
    p = PUBLIC / "probabilidades_ucl.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        top = sorted(d["equipos"], key=lambda e: -e["p_campeon"])[:8]
        lineas += [f"Corte {d.get('corte')} · {d.get('n_torneos')} torneos · semilla {d.get('semilla')}", "",
                   "| equipo | P(top 8) | P(campeón) |", "|---|---|---|"]
        lineas += [f"| {e['id']} | {e['p_top8']:.1%} | {e['p_campeon']:.1%} |" for e in top]
    if avisos:
        lineas += ["", f"**Alias nuevos ({len(avisos)})** — revisar `data/ref/alias_equipos.csv`:", ""]
        lineas += [f"- {a}" for a in avisos]
    return "\n".join(lineas) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n-torneos", type=int, default=10000)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--desde", choices=PASOS, default=PASOS[0])
    ap.add_argument("--hasta", choices=PASOS, default=PASOS[-1])
    ap.add_argument("--hoy", default=None, help="AAAA-MM-DD (por defecto, la fecha UTC de hoy)")
    a = ap.parse_args(argv)
    hoy = date.fromisoformat(a.hoy) if a.hoy else pd.Timestamp.now(tz="UTC").date()
    t = temporada_actual(hoy)
    activos = PASOS[PASOS.index(a.desde):PASOS.index(a.hasta) + 1]
    avisos: list[str] = []
    t0 = time.time()
    for paso in activos:
        print(f"\n=== {paso} ({time.time() - t0:.0f} s) ===", flush=True)
        if paso == "alias":
            avisos = paso_alias(t, hoy)
        elif paso == "simulacion":
            paso_simulacion(t, hoy, a.n_torneos, a.semilla)
        else:
            globals()[f"paso_{paso}"](t, hoy)
    texto = resumen(avisos)
    print("\n" + texto)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texto)
    print(f"listo en {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
