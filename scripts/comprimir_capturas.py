"""Reduce el peso de las capturas PNG de docs/figuras (paleta de 256 colores con difuminado).

Uso: python3 scripts/comprimir_capturas.py docs/figuras/web_*.png docs/figuras/mf_*.png
Las capturas se toman a deviceScaleFactor 2 (scripts/probar_web.mjs); sin comprimir pesan ~1-3 MB
cada una. Con paleta quedan en ~150-800 KB y se leen igual. Requiere Pillow.
"""
import os
import sys

from PIL import Image

for ruta in sys.argv[1:]:
    antes = os.path.getsize(ruta)
    im = Image.open(ruta)
    if im.mode == "P":  # ya comprimida
        continue
    im.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                               dither=Image.Dither.FLOYDSTEINBERG).save(ruta, optimize=True)
    print(f"{ruta}: {antes // 1024} → {os.path.getsize(ruta) // 1024} KB")
