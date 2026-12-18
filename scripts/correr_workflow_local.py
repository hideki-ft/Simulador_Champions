"""Corre un workflow de GitHub Actions en local, sin Docker ni `act` (PLAN Fase 5).

Uso (desde la raíz del repo):
    python3 scripts/correr_workflow_local.py .github/workflows/actualizar.yml \
        [--job actualizar] [--input n_torneos=2000] [--conservar]

Qué emula (lo justo para nuestros workflows):
- actions/checkout   → `git clone` del commit actual en un directorio temporal, en una rama local
                       que sigue a origin (como hace checkout en Actions).
- actions/setup-python → venv nuevo con `python<versión>` del sistema.
- actions/setup-node → verifica que `node` tenga la versión mayor pedida.
- actions/cache      → COPIA (no enlaza) las rutas desde el repo original: los crudos de data/raw
                       hacen de "datos de prueba" y el original nunca se modifica.
- run:               → `bash --noprofile --norc -eo pipefail` con working-directory y env del paso.
Expresiones ${{ }}: secrets.X (variable de entorno local o vacío), github.event.inputs.X / inputs.X
(de --input), github.run_id, literales '...' y el operador ||. Cualquier otra cosa es un error.

`git push` va a un repo bare desechable dentro del directorio temporal: nunca al origin real.
Necesita PyYAML (`pip install -e "pipeline[dev]"`).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
_EXPR = re.compile(r"\$\{\{\s*(.*?)\s*\}\}")


def evaluar(expr: str, inputs: dict[str, str], run_id: str) -> str:
    """Evalúa el subconjunto de expresiones de Actions que usan nuestros workflows."""
    for alt in (a.strip() for a in expr.split("||")):
        if len(alt) >= 2 and alt[0] == alt[-1] == "'":
            valor = alt[1:-1]
        elif alt.startswith("secrets."):
            valor = os.environ.get(alt.removeprefix("secrets."), "")
        elif alt.startswith(("github.event.inputs.", "inputs.")):
            valor = inputs.get(alt.rsplit(".", 1)[1], "")
        elif alt == "github.run_id":
            valor = run_id
        else:
            raise ValueError(f"expresión no soportada: ${{{{ {expr} }}}}")
        if valor:
            return valor
    return ""


def expandir(texto: str, inputs: dict[str, str], run_id: str) -> str:
    return _EXPR.sub(lambda m: evaluar(m.group(1), inputs, run_id), str(texto))


def preparar_checkout(tmp: Path) -> tuple[Path, str]:
    """Clona el repo en tmp/repo, en la rama actual siguiendo a origin; push → tmp/remoto.git."""
    rama = subprocess.run(["git", "-C", str(RAIZ), "branch", "--show-current"], check=True,
                          capture_output=True, text=True).stdout.strip() or "main"
    sucio = subprocess.run(["git", "-C", str(RAIZ), "status", "--porcelain", "--untracked-files=no"],
                           check=True, capture_output=True, text=True).stdout.strip()
    if sucio:
        print("AVISO: hay cambios sin commit; el checkout usa el último commit, como Actions.")
    repo = tmp / "repo"
    subprocess.run(["git", "clone", "--quiet", str(RAIZ), str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "--quiet", "-B", rama, f"origin/{rama}"], check=True)
    remoto = tmp / "remoto.git"
    subprocess.run(["git", "init", "--quiet", "--bare", str(remoto)], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "set-url", "--push", "origin", str(remoto)], check=True)
    return repo, rama


def accion(uses: str, con: dict, repo: Path, tmp: Path, entorno: dict[str, str]) -> str:
    """Emula un paso `uses:`. Devuelve una línea de resultado."""
    nombre = uses.split("@")[0]
    if nombre == "actions/checkout":
        return f"checkout ya hecho en {repo}"
    if nombre == "actions/setup-python":
        version = str(con.get("python-version", "3"))
        exe = shutil.which(f"python{version}") or sys.executable
        venv = tmp / "venv"
        if not venv.exists():
            subprocess.run([exe, "-m", "venv", str(venv)], check=True)
            subprocess.run([str(venv / "bin" / "python"), "-m", "pip", "install", "-q", "--upgrade", "pip"],
                           check=True)
        entorno["PATH"] = f"{venv / 'bin'}{os.pathsep}{entorno['PATH']}"
        entorno["VIRTUAL_ENV"] = str(venv)
        return f"venv {venv} con {exe}"
    if nombre == "actions/setup-node":
        pedida = int(str(con.get("node-version", "0")).split(".")[0])
        v = subprocess.run(["node", "--version"], check=True, capture_output=True, text=True,
                           env=entorno).stdout.strip()
        if int(v.lstrip("v").split(".")[0]) < pedida:
            raise RuntimeError(f"node {v} < {pedida}")
        return f"node {v} (pedida {pedida})"
    if nombre == "actions/cache":
        copiadas = []
        for ruta in str(con.get("path", "")).split():
            origen, destino = RAIZ / ruta, repo / ruta
            if origen.exists():
                shutil.copytree(origen, destino, dirs_exist_ok=True, symlinks=False)
                copiadas.append(ruta)
        return f"caché restaurada por copia: {', '.join(copiadas) or '(nada)'}"
    raise ValueError(f"acción no emulada: {uses}")


def correr(workflow: Path, job: str | None, inputs: dict[str, str], tmp: Path) -> int:
    wf = yaml.safe_load(workflow.read_text(encoding="utf-8"))
    jobs = wf["jobs"]
    job = job or next(iter(jobs))
    j = jobs[job]
    # inputs de workflow_dispatch: los no dados quedan vacíos, como en una corrida por cron
    disparadores = wf.get(True, wf.get("on", {})) or {}
    declarados = ((disparadores.get("workflow_dispatch") or {}).get("inputs") or {}) \
        if isinstance(disparadores, dict) else {}
    for k in inputs:
        if k not in declarados:
            raise ValueError(f"input no declarado en el workflow: {k}")
    run_id = f"local-{int(time.time())}"
    repo, rama = preparar_checkout(tmp)
    resumen = tmp / "step_summary.md"
    resumen.touch()
    entorno = dict(os.environ)
    entorno.pop("VIRTUAL_ENV", None)
    entorno.update({"CI": "true", "GITHUB_ACTIONS": "true", "GITHUB_WORKSPACE": str(repo),
                    "GITHUB_RUN_ID": run_id, "GITHUB_REF_NAME": rama, "GITHUB_STEP_SUMMARY": str(resumen)})
    entorno.update({k: expandir(v, inputs, run_id) for k, v in (wf.get("env") or {}).items()})
    entorno.update({k: expandir(v, inputs, run_id) for k, v in (j.get("env") or {}).items()})
    dir_defecto = ((j.get("defaults") or {}).get("run") or {}).get("working-directory") \
        or ((wf.get("defaults") or {}).get("run") or {}).get("working-directory") or "."
    print(f"workflow {workflow.name} · job {job} · rama {rama} · {tmp}")
    t0 = time.time()
    for i, paso in enumerate(j["steps"], 1):
        nombre = paso.get("name") or paso.get("uses") or paso["run"].splitlines()[0][:60]
        print(f"\n::: paso {i}: {nombre} ({time.time() - t0:.0f} s)", flush=True)
        if "uses" in paso:
            print("    " + accion(paso["uses"], paso.get("with") or {}, repo, tmp, entorno), flush=True)
            continue
        env = dict(entorno)
        env.update({k: expandir(v, inputs, run_id) for k, v in (paso.get("env") or {}).items()})
        guion = tmp / f"paso_{i}.sh"
        guion.write_text(expandir(paso["run"], inputs, run_id), encoding="utf-8")
        cwd = repo / paso.get("working-directory", dir_defecto)
        r = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(guion)], cwd=cwd, env=env)
        if r.returncode != 0:
            print(f"\nFALLÓ el paso {i} ({nombre}) con código {r.returncode}")
            return r.returncode
    print(f"\n=== workflow completo en {time.time() - t0:.0f} s ===")
    texto = resumen.read_text(encoding="utf-8")
    if texto.strip():
        print("\n--- GITHUB_STEP_SUMMARY ---\n" + texto)
    empujado = subprocess.run(["git", "-C", str(tmp / "remoto.git"), "log", "--oneline", "-1", rama],
                              capture_output=True, text=True)
    if empujado.returncode == 0:
        print(f"push (al repo desechable): {empujado.stdout.strip()}")
        print(subprocess.run(["git", "-C", str(repo), "show", "--stat", "--format=", "HEAD"],
                             capture_output=True, text=True).stdout)
    else:
        print("sin push (no hubo cambios que commitear)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workflow", type=Path)
    ap.add_argument("--job", default=None)
    ap.add_argument("--input", action="append", default=[], metavar="CLAVE=VALOR")
    ap.add_argument("--dir", type=Path, default=None, help="directorio de trabajo (por defecto, uno temporal)")
    ap.add_argument("--conservar", action="store_true", help="no borrar el directorio temporal")
    a = ap.parse_args(argv)
    inputs = dict(kv.split("=", 1) for kv in a.input)
    tmp = a.dir or Path(tempfile.mkdtemp(prefix="workflow_local_"))
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        return correr(a.workflow.resolve(), a.job, inputs, tmp)
    finally:
        if a.conservar or a.dir:
            print(f"(directorio conservado: {tmp})")
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
