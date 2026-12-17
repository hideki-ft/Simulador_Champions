"""Reporte comparativo de modelos sobre las predicciones del walk-forward — MODELO §8.

Para cada subconjunto de partidos (UCL; ligas domésticas; ligas con cuota de cierre) compara
los modelos SOBRE LOS MISMOS PARTIDOS (intersección de los que tienen predicción):

    RPS medio con IC95 bootstrap · log-loss · Brier
    ΔRPS = RPS_modelo − RPS_referencia, con IC95 bootstrap PAREADO y p de Diebold-Mariano

Regla 1 de CLAUDE.md: si el IC95 de ΔRPS contiene el 0, no se declara mejora.

Uso:
    python -m simchamp.evaluacion.reporte --split tuning --modelos maher__... motor_v1 mercado \\
        [--referencia maher__...] [--registrar] [--figura fase2]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from simchamp.evaluacion import metricas
from simchamp.evaluacion.walk_forward import RAIZ, UEFA, leer_meta, ruta_preds

EXPERIMENTOS = RAIZ / "docs" / "experimentos.md"
FIGURAS = RAIZ / "docs" / "figuras"
SUBCONJUNTOS = ("UCL", "ligas", "ligas_con_cuota")
# Paleta categórica validada (skill dataviz, slots 1–4 en orden fijo, fondo claro).
COLORES = ["#257de0", "#f47230", "#00b894", "#f2a600"]


def cargar(etq: str, split: str) -> tuple[pd.DataFrame, dict]:
    ruta = ruta_preds(etq, split)
    return pd.read_parquet(ruta), leer_meta(ruta)


def mascara(df: pd.DataFrame, sub: str) -> pd.Series:
    if sub == "UCL":
        return df["competicion"] == "UCL"
    es_liga = ~df["competicion"].isin(UEFA)
    return es_liga


def comparar(preds: dict[str, pd.DataFrame], sub: str, referencia: str,
             ids_con_cuota: set | None = None) -> pd.DataFrame:
    """Tabla del subconjunto: una fila por modelo, sobre la intersección de partidos válidos."""
    validos = {}
    for etq, df in preds.items():
        d = df[mascara(df, sub)]
        if sub == "ligas_con_cuota":
            d = d[d["id_partido"].isin(ids_con_cuota or set())]
        completo = d[["p_l", "p_e", "p_v"]].notna().all(axis=1)
        if sub != "ligas_con_cuota" and not completo.all():
            continue  # modelo que no cubre todo el subconjunto (p. ej. el mercado sin cuotas)
        d = d[completo]
        if len(d):
            validos[etq] = d.set_index(["id_partido", "origen"])
    if not validos:
        return pd.DataFrame()
    comunes = sorted(set.intersection(*(set(d.index) for d in validos.values())))
    filas = []
    ref = validos.get(referencia)
    rps_ref = None
    if ref is not None:
        r = ref.loc[comunes]
        rps_ref = metricas.rps(r[["p_l", "p_e", "p_v"]].to_numpy(), r["resultado"].to_numpy())
    for etq, d in validos.items():
        d = d.loc[comunes]
        p, o = d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy()
        r = metricas.rps(p, o)
        media, lo, hi = metricas.bootstrap_ic(r)
        ll, ll_lo, ll_hi = metricas.bootstrap_ic(metricas.log_loss(p, o))
        br, br_lo, br_hi = metricas.bootstrap_ic(metricas.brier(p, o))
        fila = dict(subconjunto=sub, modelo=etq, n=len(r), rps=media, rps_lo=lo, rps_hi=hi,
                    log_loss=ll, log_loss_lo=ll_lo, log_loss_hi=ll_hi, brier=br, brier_lo=br_lo, brier_hi=br_hi,
                    goles_pred=float((d["lambda_l"] + d["lambda_v"]).mean()),
                    goles_real=float((d["gl90"] + d["gv90"]).mean()))
        if rps_ref is not None and etq != referencia:
            dm, dlo, dhi = metricas.bootstrap_diferencia(r, rps_ref)
            fila.update(d_rps=dm, d_lo=dlo, d_hi=dhi, dm_p=metricas.diebold_mariano(r, rps_ref)[1])
        filas.append(fila)
    return pd.DataFrame(filas)


def tabla_markdown(t: pd.DataFrame, referencia: str) -> str:
    lineas = [f"| subconjunto | modelo | n | RPS [IC95] | log-loss | Brier | goles pred/real | "
              f"ΔRPS vs `{referencia}` [IC95] | p DM |", "|---|---|---|---|---|---|---|---|---|"]
    for _, f in t.iterrows():
        d = (f"{f['d_rps']:+.4f} [{f['d_lo']:+.4f}, {f['d_hi']:+.4f}]"
             if "d_rps" in f and pd.notna(f.get("d_rps")) else "—")
        p = f"{f['dm_p']:.3g}" if "dm_p" in f and pd.notna(f.get("dm_p")) else "—"
        gp = f"{f['goles_pred']:.2f}" if pd.notna(f["goles_pred"]) else "—"
        lineas.append(f"| {f['subconjunto']} | `{f['modelo']}` | {f['n']} | {f['rps']:.4f} "
                      f"[{f['rps_lo']:.4f}, {f['rps_hi']:.4f}] | {f['log_loss']:.4f} | {f['brier']:.4f} | "
                      f"{gp}/{f['goles_real']:.2f} | {d} | {p} |")
    return "\n".join(lineas)


def registrar(t: pd.DataFrame, metas: dict[str, dict], split: str, referencia: str,
              omitir_referencia: bool = False) -> None:
    """Agrega una fila por (modelo, subconjunto) a la tabla de docs/experimentos.md.

    omitir_referencia: no repetir la fila de la referencia (ya registrada en el paso anterior).
    """
    if omitir_referencia:
        t = t[t["modelo"] != referencia]
    texto = EXPERIMENTOS.read_text(encoding="utf-8").splitlines()
    i = next(k for k, l in enumerate(texto) if l.startswith("|---|---|"))
    while i + 1 < len(texto) and texto[i + 1].startswith("|"):
        i += 1
    hoy = pd.Timestamp.now().strftime("%Y-%m-%d")
    nuevas = []
    for _, f in t.iterrows():
        m = metas[f["modelo"]]
        d = (f"ΔRPS vs {referencia} {f['d_rps']:+.4f} [{f['d_lo']:+.4f}, {f['d_hi']:+.4f}]; "
             if pd.notna(f.get("d_rps", np.nan)) else "")
        nota = (f"{f['subconjunto']}; {d}commit {m.get('commit', '?')}; `{m.get('comando', '')}`")
        nuevas.append(f"| {hoy} | {f['modelo']} | {split} | {f['n']} | {f['rps']:.4f} | "
                      f"[{f['rps_lo']:.4f}, {f['rps_hi']:.4f}] | {f['log_loss']:.4f} | {f['brier']:.4f} | {nota} |")
    texto[i + 1:i + 1] = nuevas
    EXPERIMENTOS.write_text("\n".join(texto) + "\n", encoding="utf-8")


def figura_calibracion(preds: dict[str, pd.DataFrame], sub: str, ruta: Path, titulo: str) -> None:
    """Curva de calibración por deciles: 3 paneles (local, empate, visita), una serie por modelo."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ejes = plt.subplots(1, 3, figsize=(12, 4.2), sharex=True, sharey=True)
    nombres = {"local": "Gana local", "empate": "Empate", "visita": "Gana visita"}
    series = [(etq, df) for etq, df in preds.items()]
    for k, (etq, df) in enumerate(series[:len(COLORES)]):
        d = df[mascara(df, sub)]
        d = d[d[["p_l", "p_e", "p_v"]].notna().all(axis=1)]
        if d.empty:
            continue
        cal = metricas.calibracion(d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy())
        for eje, (res, g) in zip(ejes, cal.groupby("resultado", sort=False)):
            eje.plot(g["p_media"], g["frecuencia"], "-o", color=COLORES[k], lw=2, ms=6,
                     mec="white", mew=1.5, label=etq)
            eje.set_title(nombres[res], fontsize=11, color="#333333")
    for eje in ejes:
        eje.plot([0, 1], [0, 1], color="#9c9c9c", lw=1, ls="--", zorder=0)
        eje.set_xlim(0, 1)
        eje.set_ylim(0, 1)
        eje.grid(color="#e6e6e6", lw=0.8)
        eje.set_axisbelow(True)
        for lado in ("top", "right"):
            eje.spines[lado].set_visible(False)
        eje.tick_params(colors="#555555", labelsize=9)
        eje.set_xlabel("probabilidad pronosticada (decil)", fontsize=9, color="#555555")
    ejes[0].set_ylabel("frecuencia observada", fontsize=9, color="#555555")
    ejes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle(titulo, fontsize=12, color="#222222")
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=150, facecolor="white")
    plt.close(fig)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", required=True)
    ap.add_argument("--modelos", nargs="+", required=True, help="etiquetas de preds_<etiqueta>_<split>")
    ap.add_argument("--referencia", default=None)
    ap.add_argument("--mercado", default="mercado", help="etiqueta del mercado para 'ligas_con_cuota'")
    ap.add_argument("--registrar", action="store_true", help="agregar filas a docs/experimentos.md")
    ap.add_argument("--omitir-referencia", action="store_true", help="no registrar de nuevo la referencia")
    ap.add_argument("--figura", default=None, help="prefijo de las figuras en docs/figuras/")
    ap.add_argument("--subconjuntos", nargs="+", default=list(SUBCONJUNTOS), choices=SUBCONJUNTOS)
    a = ap.parse_args(argv)

    preds, metas = {}, {}
    for etq in a.modelos:
        preds[etq], metas[etq] = cargar(etq, a.split)
    ref = a.referencia or a.modelos[0]
    ids_cuota = None
    if a.mercado in preds:
        m = preds[a.mercado]
        ids_cuota = set(m.loc[m["p_l"].notna(), "id_partido"])
    tablas = [comparar(preds, s, ref, ids_cuota) for s in a.subconjuntos]
    t = pd.concat([x for x in tablas if len(x)], ignore_index=True)
    print(tabla_markdown(t, ref))
    if a.registrar:
        registrar(t, metas, a.split, ref, a.omitir_referencia)
        print(f"→ {EXPERIMENTOS.relative_to(RAIZ)}")
    if a.figura:
        for sub in ("UCL", "ligas"):
            ruta = FIGURAS / f"{a.figura}_calibracion_{sub.lower()}_{a.split}.png"
            figura_calibracion(preds, sub, ruta, f"Calibración por deciles · {sub} · split {a.split}")
            print(f"→ {ruta.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
