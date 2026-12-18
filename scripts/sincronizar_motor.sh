#!/usr/bin/env bash
# Copia fijada de Motor2 (motor/*.js) y de los datos públicos a mundial-fighter/motor2/
# (docs/MUNDIAL_FIGHTER.md §2). Mundial Fighter no tiene build ni CDNs: usa esta copia local.
#
# Uso:
#   scripts/sincronizar_motor.sh [RUTA_MUNDIAL_FIGHTER]            copia y escribe motor2/VERSION
#   scripts/sincronizar_motor.sh --verificar [RUTA_MUNDIAL_FIGHTER] solo comprueba la copia
#
# motor2/VERSION guarda el commit de simulador_champions y el sha256 de cada archivo copiado.
# --verificar falla si un archivo de motor2/ no coincide con su sha256 (alguien lo editó a mano)
# o si falta. Para actualizar el motor del juego se vuelve a correr este script, nunca se edita
# motor2/ directamente.
set -euo pipefail

verificar=0
if [[ "${1:-}" == "--verificar" ]]; then verificar=1; shift; fi

raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mf="${1:-$raiz/../mundial-fighter}"
destino="$mf/motor2"

if [[ ! -d "$mf" ]]; then
  echo "No existe la carpeta de mundial-fighter: $mf" >&2
  exit 1
fi

# Motor: los módulos de primer nivel (sin tests ni CLI, que el juego no necesita).
mapfile -t motor < <(cd "$raiz/motor" && ls -1 *.js | sort)
# Datos derivados que usa el juego (los que existan; params_mundial llega con la Fase 3b).
datos=(params_ucl.json calendario_ucl.json params_mundial.json calendario_mundial.json
       elo.json elo_selecciones.json forma.json)

if [[ $verificar -eq 1 ]]; then
  [[ -f "$destino/VERSION" ]] || { echo "Falta $destino/VERSION" >&2; exit 1; }
  errores=0
  while read -r suma ruta; do
    [[ "$suma" =~ ^[0-9a-f]{64}$ ]] || continue
    if [[ ! -f "$destino/$ruta" ]]; then
      echo "Falta motor2/$ruta" >&2; errores=$((errores + 1)); continue
    fi
    actual="$(sha256sum "$destino/$ruta" | cut -d' ' -f1)"
    if [[ "$actual" != "$suma" ]]; then
      echo "motor2/$ruta no coincide con VERSION (¿editado a mano?)" >&2; errores=$((errores + 1))
    fi
  done < "$destino/VERSION"
  if [[ $errores -gt 0 ]]; then exit 1; fi
  echo "motor2/ coincide con VERSION ($(head -n 1 "$destino/VERSION"))"
  exit 0
fi

mkdir -p "$destino/datos"
# Se borra lo que haya de antes para no dejar módulos huérfanos de una versión vieja.
find "$destino" -maxdepth 1 -name '*.js' -delete
find "$destino/datos" -maxdepth 1 -name '*.json' -delete

copiados=()
for f in "${motor[@]}"; do
  cp "$raiz/motor/$f" "$destino/$f"
  copiados+=("$f")
done
for f in "${datos[@]}"; do
  if [[ -f "$raiz/public/data/$f" ]]; then
    cp "$raiz/public/data/$f" "$destino/datos/$f"
    copiados+=("datos/$f")
  fi
done

commit="$(git -C "$raiz" rev-parse --short=12 HEAD 2>/dev/null || echo desconocido)"
sucio=""
if ! git -C "$raiz" diff --quiet -- motor public/data 2>/dev/null; then sucio=" (con cambios sin commitear)"; fi
{
  echo "simulador_champions ${commit}${sucio} · $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "# sha256  archivo (relativo a motor2/). No editar a mano: correr scripts/sincronizar_motor.sh"
  for f in "${copiados[@]}"; do
    echo "$(sha256sum "$destino/$f" | cut -d' ' -f1)  $f"
  done
} > "$destino/VERSION"

echo "Copiados ${#copiados[@]} archivos a $destino (commit $commit$sucio)"

# Datos por competición del juego (datos/mundial2026.json y datos/ucl2026.json) a partir de la copia.
if [[ -f "$mf/herramientas/generar_datos.mjs" ]]; then
  node "$mf/herramientas/generar_datos.mjs"
fi
