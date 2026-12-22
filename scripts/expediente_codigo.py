"""Código fuente para el registro en INDECOPI: PDF paginado y ZIP de los dos repositorios.

    python scripts/expediente_codigo.py --mf ../mundial-fighter --salida <carpeta> \\
        --commit-mf 6cf60fe --commit-sim <hash>

Usa solo archivos versionados (git archive de cada commit): sin historial, claves ni datos crudos. El PDF trae
el código escrito; los datos generados y las copias idénticas van solo en el ZIP y se listan en el índice.
Requiere reportlab (pip install reportlab). Ver docs/PENDIENTES.md, sección INDECOPI.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import re
import subprocess
import tarfile
import zipfile
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

EXT = {".js", ".mjs", ".cjs", ".py", ".css", ".html", ".sh", ".yml", ".toml"}
SOLO_ZIP = re.compile(r"(^|/)(motor2|docs)/|sprites_datos\.js$")
FUERA_ZIP = re.compile(r"/(docs/figuras|\.claude)/|\.env|/scripts/expediente_codigo\.py$"
                       r"|/docs/PENDIENTES\.md$|^mundial-fighter/motor\.js$|/legacy/motor_v1\.js$")
SECRETO = re.compile(r"-{5}BEGIN|AKIA[0-9A-Z]{16}|gh[pousr]_\w{30,}|sk-[\w-]{20,}"
                     r"|(?i:(api[_-]?key|token|secret|clave)\s*[:=]\s*['\"][0-9a-f]{24,}['\"])")
MONO, NEGRA = "DejaVuSansMono", "DejaVuSansMono-Bold"
FUENTES = Path("/usr/share/fonts/truetype/dejavu")
ANCHO, LINEAS, CUERPO, PASO = 128, 88, 6.4, 8.3


def git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def archivos(repo: Path, nombre: str, commit: str) -> dict[str, bytes]:
    with tarfile.open(fileobj=io.BytesIO(git(repo, "archive", commit))) as t:
        return {f"{nombre}/{m.name}": t.extractfile(m).read() for m in t.getmembers() if m.isfile()}


def envolver(linea: str) -> list[str]:
    linea = linea.expandtabs(4)
    return [linea[i:i + ANCHO] for i in range(0, len(linea), ANCHO)] or [""]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mf", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--commit-mf", default="HEAD")
    p.add_argument("--commit-sim", default="HEAD")
    a = p.parse_args()
    sim = Path(__file__).resolve().parents[1]
    a.salida.mkdir(parents=True, exist_ok=True)
    repos = [(a.mf, "mundial-fighter", a.commit_mf), (sim, "Simulador_Champions", a.commit_sim)]
    todo: dict[str, bytes] = {}
    datos = []
    for repo, nombre, commit in repos:
        h, f = git(repo, "log", "-1", "--format=%H %cs", commit).decode().split()
        datos.append((nombre, h, f))
        todo |= archivos(repo, nombre, commit)
    todo = {k: v for k, v in todo.items() if not FUERA_ZIP.search(k)}
    for k, v in todo.items():
        if m := SECRETO.search(v.decode("utf-8", "ignore")):
            raise SystemExit(f"posible secreto en {k}: {m.group(0)[:12]}…")

    with zipfile.ZipFile(a.salida / "03_Codigo_fuente_completo.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for k in sorted(todo):
            z.writestr(k, todo[k])

    codigo = [k for k in todo if Path(k).suffix in EXT and not SOLO_ZIP.search(k)]
    prueba = lambda k: "/tests/" in k or "/pruebas/" in k
    codigo.sort(key=lambda k: (k.startswith("Simulador"), prueba(k), k))
    aparte = sorted(k for k in todo if Path(k).suffix in EXT and SOLO_ZIP.search(k) and "/docs/" not in k)

    # Primero se pagina todo para que el índice lleve el número de página.
    cuerpo: list[tuple[str, list[tuple[str, str]]]] = []
    inicio: dict[str, int] = {}
    n_lineas: dict[str, int] = {}
    for k in codigo:
        texto = todo[k].decode("utf-8").rstrip("\n").split("\n")
        n_lineas[k] = len(texto)
        filas = [(str(i) if j == 0 else "", t) for i, l in enumerate(texto, 1) for j, t in enumerate(envolver(l))]
        inicio[k] = len(cuerpo)
        cuerpo += [(k, filas[i:i + LINEAS]) for i in range(0, len(filas), LINEAS)]
    por_hoja = 78
    indice = [codigo[i:i + por_hoja] for i in range(0, len(codigo), por_hoja)]
    previas = 1 + len(indice)
    total = previas + len(cuerpo)

    pdfmetrics.registerFont(TTFont(MONO, FUENTES / "DejaVuSansMono.ttf"))
    pdfmetrics.registerFont(TTFont(NEGRA, FUENTES / "DejaVuSansMono-Bold.ttf"))
    glifos = pdfmetrics.getFont(MONO).face.charToGlyph
    limpio = lambda s: "".join(c if ord(c) in glifos else ("" if ord(c) in (0xFE0F, 0x200D) else "□") for c in s)
    W, H = A4
    c = Canvas(str(a.salida / "03_Codigo_fuente.pdf"), pagesize=A4, pageCompression=1)
    c.setTitle("Mundial Fighter: código fuente")
    pagina = 0

    def pie(cabecera: str = "") -> None:
        nonlocal pagina
        pagina += 1
        c.setFillGray(0.35)
        c.setFont(MONO, 6.5)
        c.drawString(40, H - 28, cabecera)
        c.drawString(40, 22, "Mundial Fighter: código fuente")
        c.drawRightString(W - 40, 22, f"Página {pagina} de {total}")
        c.setFillGray(0)
        c.showPage()

    c.setFont(NEGRA, 22)
    c.drawString(40, H - 110, "MUNDIAL FIGHTER")
    c.setFont(MONO, 13)
    c.drawString(40, H - 134, "Código fuente")
    y = H - 180
    texto = []
    for nombre, h, f in datos:
        texto += [f"Componente: {nombre}", f"  Commit: {h}", f"  Fecha:  {f}", ""]
    texto += [f"Archivos impresos: {len(codigo)}", f"Líneas de código impresas: {sum(n_lineas.values()):,}",
              f"Generado: {datetime.now():%Y-%m-%d}", "",
              "Este documento imprime el código escrito del programa: el juego, el motor de simulación, el sistema",
              "de estimación, la web de probabilidades, el intermediario en vivo y las pruebas.", "",
              "Las líneas largas continúan en la fila siguiente, sin número. El signo □ reemplaza a los emojis,",
              "que la tipografía no puede imprimir. El archivo ZIP conserva los caracteres originales.", "",
              "Solo en el ZIP, por ser copias idénticas o datos generados:"]
    texto += [f"  {k}  (sha256 {hashlib.sha256(todo[k]).hexdigest()[:16]})" for k in aparte]
    texto += ["", "El ZIP contiene además los datos, las imágenes del juego y la documentación del proyecto.",
              "No incluye las capturas de docs/figuras, las notas de pendientes ni el script que genera este documento.",
              "", "Motor v1 (mundial-fighter/motor.js y Simulador_Champions/legacy/motor_v1.js): no se incluye.",
              "Es el traslado de un programa anterior, el juego no lo ejecuta y no forma parte de la obra que se presenta."]
    c.setFont(MONO, 8)
    for t in texto:
        c.drawString(40, y, t)
        y -= 12
    pie()
    for hoja in indice:
        c.setFont(NEGRA, 11)
        c.drawString(40, H - 52, "Índice de archivos")
        y = H - 72
        for k in hoja:
            c.setFont(MONO, 7)
            c.drawString(40, y, k)
            c.drawRightString(W - 100, y, f"{n_lineas[k]:,} líneas")
            c.drawRightString(W - 40, y, f"pág. {previas + inicio[k] + 1}")
            c.linkRect("", f"a{codigo.index(k)}", (40, y - 2, W - 40, y + 7), thickness=0)
            y -= 9
        pie()
    for i, (k, filas) in enumerate(cuerpo):
        if inicio[k] == i:
            c.bookmarkPage(f"a{codigo.index(k)}")
            c.addOutlineEntry(k, f"a{codigo.index(k)}", 0)
        y = H - 46
        for num, t in filas:
            c.setFont(MONO, CUERPO)
            c.setFillGray(0.55)
            c.drawRightString(62, y, num)
            c.setFillGray(0)
            c.drawString(68, y, limpio(t))
            y -= PASO
        pie(k)
    c.save()
    print(f"{total} páginas, {len(codigo)} archivos, {sum(n_lineas.values())} líneas, {len(todo)} en el ZIP")


if __name__ == "__main__":
    main()
