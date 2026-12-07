#!/usr/bin/env bash
#
# meta-abgleichen.sh – hält die Kopien des OpenSlides-Datenmodells gleich.
#
# Das Datenmodell (models.yml, Rechte, Hilfsskripte) liegt bei OpenSlides im
# Repo "openslides-meta" und ist in mehreren Diensten als Kopie eingebettet.
# Wer das Datenmodell ändert, ändert es an EINER Stelle (Standard:
# openslides-backend/meta) und verteilt es mit diesem Skript auf die anderen.
#
#   gruene/scripts/meta-abgleichen.sh              # backend/meta -> alle anderen
#   gruene/scripts/meta-abgleichen.sh --pruefen    # nur prüfen, nichts ändern
#   gruene/scripts/meta-abgleichen.sh openslides-client/meta   # andere Quelle
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
KOPIEN=(openslides-backend/meta openslides-client/meta openslides-search-service/meta lib/openslides-go/meta)

PRUEFEN=""
QUELLE="openslides-backend/meta"
for arg in "$@"; do
  case "$arg" in
    --pruefen) PRUEFEN=1 ;;
    -h|--help) sed -n '3,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) QUELLE="${arg%/}" ;;
  esac
done
[[ -d "$REPO_ROOT/$QUELLE" ]] || { echo "Quelle nicht gefunden: $QUELLE" >&2; exit 1; }

abweichend=0
for ziel in "${KOPIEN[@]}"; do
  [[ "$ziel" == "$QUELLE" ]] && continue
  if diff -rq -x __pycache__ "$REPO_ROOT/$QUELLE" "$REPO_ROOT/$ziel" >/dev/null 2>&1; then
    echo "gleich:      $ziel"
    continue
  fi
  abweichend=1
  if [[ -n "$PRUEFEN" ]]; then
    echo "ABWEICHEND:  $ziel"
    diff -rq -x __pycache__ "$REPO_ROOT/$QUELLE" "$REPO_ROOT/$ziel" | sed 's/^/    /' || true
  else
    rm -rf "${REPO_ROOT:?}/$ziel"
    cp -a "$REPO_ROOT/$QUELLE" "$REPO_ROOT/$ziel"
    find "$REPO_ROOT/$ziel" -type d -name __pycache__ -prune -exec rm -rf {} +
    echo "aktualisiert: $ziel"
  fi
done

if [[ -n "$PRUEFEN" && "$abweichend" -eq 1 ]]; then
  echo
  echo "Zum Angleichen: $0 $QUELLE"
  exit 1
fi
