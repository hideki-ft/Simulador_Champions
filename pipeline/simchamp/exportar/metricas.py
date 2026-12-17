"""Resumen público de métricas fuera de muestra → public/data/metricas.json (página de metodología).

Lee las predicciones que guardó walk_forward (data/interim/preds) y arma, por subconjunto, la misma
tabla que `reporte.comparar` (intersección de partidos, RPS con IC bootstrap 95%, ΔRPS pareado
contra una referencia). Solo publica agregados: nunca predicciones ni datos crudos (regla 5).

Uso (desde pipeline/):
    python -m simchamp.exportar.metricas --split holdout \
        --ucl "Motor v1=<etq>" "Maher=<etq>" "Dixon-Coles final=<etq>" --referencia "Maher" \
        --ligas "Dixon-Coles final=<etq>" "Mercado=<etq_mercado>" --mercado "Mercado" \
        [--selecciones bloque.json] [--trps trps.json] [--figura "docs/figuras/x.png=Texto"]
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from simchamp.evaluacion import reporte
from simchamp.evaluacion.walk_forward import SPLITS

RAIZ = Path(__file__).resolve().parents[3]


def _par(texto: str) -> tuple[str, str]:
    nombre, _, etq = texto.partition("=")
    if not etq:
        raise argparse.ArgumentTypeError(f"se espera NOMBRE=ETIQUETA, llegó {texto!r}")
    return nombre.strip(), etq.strip()


def bloque(preds: dict[str, pd.DataFrame], sub: str, referencia: str | None,
           ids_con_cuota: set | None = None) -> dict | None:
    """Tabla de un subconjunto en formato JSON. preds: nombre visible → predicciones."""
    t = reporte.comparar(preds, sub, referencia, ids_con_cuota)
    if t.empty:
        return None
    modelos = []
    for _, f in t.iterrows():
        m = dict(nombre=f["modelo"], rps=round(float(f["rps"]), 6),
                 rps_ic=[round(float(f["rps_lo"]), 6), round(float(f["rps_hi"]), 6)],
                 log_loss=round(float(f["log_loss"]), 6),
                 log_loss_ic=[round(float(f["log_loss_lo"]), 6), round(float(f["log_loss_hi"]), 6)],
                 brier=round(float(f["brier"]), 6),
                 brier_ic=[round(float(f["brier_lo"]), 6), round(float(f["brier_hi"]), 6)],
                 delta_rps=None, delta_ic=None, dm_p=None)
        if "d_rps" in f and pd.notna(f.get("d_rps")):
            m.update(delta_rps=round(float(f["d_rps"]), 6),
                     delta_ic=[round(float(f["d_lo"]), 6), round(float(f["d_hi"]), 6)],
                     dm_p=float(f["dm_p"]))
        modelos.append(m)
    return dict(n=int(t["n"].iloc[0]), referencia_nombre=referencia, modelos=modelos)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="holdout", choices=list(SPLITS))
    ap.add_argument("--ucl", nargs="+", type=_par, required=True, metavar="NOMBRE=ETIQUETA")
    ap.add_argument("--referencia", default=None, help="nombre visible de la referencia del ΔRPS")
    ap.add_argument("--ligas", nargs="*", type=_par, default=[], metavar="NOMBRE=ETIQUETA")
    ap.add_argument("--mercado", default=None, help="nombre visible del mercado (define ligas con cuota)")
    ap.add_argument("--selecciones", type=Path, default=None, help="bloque JSON ya calculado (Fase 3b)")
    ap.add_argument("--trps", type=Path, default=None, help="lista JSON [{torneo, k_sim, trps}]")
    ap.add_argument("--figura", nargs="*", default=[], metavar="RUTA=TEXTO")
    ap.add_argument("--salida", type=Path, default=RAIZ / "public" / "data" / "metricas.json")
    a = ap.parse_args(argv)

    temporadas = SPLITS[a.split]
    salida = dict(esquema=1, generado=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  split=a.split, figuras=[dict(src=s, alt=t) for s, t in map(_par, a.figura)])
    preds = {n: reporte.cargar(e, a.split)[0] for n, e in a.ucl}
    b = bloque(preds, "UCL", a.referencia)
    if b:
        salida["ucl"] = dict(b, desde=temporadas[0], hasta=temporadas[-1])
    if a.ligas:
        pl = {n: reporte.cargar(e, a.split)[0] for n, e in a.ligas}
        ids = None
        if a.mercado in pl:
            m = pl[a.mercado]
            ids = set(m.loc[m["p_l"].notna(), "id_partido"])
        b = bloque(pl, "ligas_con_cuota", a.mercado, ids)
        if b:
            salida["ligas"] = b
    if a.selecciones:
        salida["selecciones"] = json.loads(a.selecciones.read_text(encoding="utf-8"))
    if a.trps:
        salida["trps"] = json.loads(a.trps.read_text(encoding="utf-8"))
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    a.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"→ {a.salida}")


if __name__ == "__main__":
    main()
