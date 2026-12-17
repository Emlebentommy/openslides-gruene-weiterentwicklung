#!/usr/bin/env bash
#
# bauen.sh – baut die selbst gebauten OpenSlides-Dienste als Images und lädt
# sie in eine Registry hoch. Von dort holt Dokploy sie
# (gruene/dokploy/docker-compose.yml). Gebaut wird nicht auf dem Server,
# sondern z. B. in der Entwicklungs-VM, weil vor allem der Client beim Bauen
# mehrere GB Arbeitsspeicher braucht.
#
# Aufruf:
#   docker login <registry>
#   OS_REGISTRY=<registry>/openslides gruene/dokploy/bauen.sh [dienst …]
#
# Ohne Dienstnamen werden alle acht Dienste gebaut, die die Compose-Datei aus
# der Registry erwartet (alle mit demselben Tag, auch unveränderte): proxy client backend autoupdate icc projector search
# vote. auth und media kommen als offizielle Images von ghcr.io.
#
# Die Go-Dienste werden wie in gruene/scripts/instanz.sh mit der lokalen
# Bibliothek lib/openslides-go gebaut (Docker-Ziel prod-gowork).
#
# OS_TAG=<tag> setzt den Tag selbst. Ohne Angabe: <VERSION>-gruene-<Commit>,
# damit jede neue Version einen eigenen Tag hat und Dokploy sie sicher lädt.
# OS_PUSH=0 baut nur und lädt nichts hoch.
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
REG="${OS_REGISTRY:?Bitte OS_REGISTRY setzen, z. B. registry.example.org/openslides}"
VERSION="$(tr -d '[:space:]' < "$REPO_ROOT/VERSION")"
TAG="${OS_TAG:-${VERSION}-gruene-$(git -C "$REPO_ROOT" rev-parse --short=7 HEAD)}"
PUSH="${OS_PUSH:-1}"

ALLE=(proxy client backend autoupdate icc projector search vote)
GO_DIENSTE=" autoupdate icc projector search vote "

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

info() { printf '\e[32;1m==>\e[0m %s\n' "$*"; }

verzeichnis() {
  case "$1" in
    proxy|client|backend) echo "openslides-$1" ;;
    *) echo "openslides-$1-service" ;;
  esac
}

baue() {
  local name="$1" v kontext ziel=() bild
  v="$(verzeichnis "$name")"
  [[ -d "$REPO_ROOT/$v" ]] || { echo "Unbekannter Dienst: $name" >&2; exit 1; }
  kontext="$REPO_ROOT/$v"
  if [[ "$GO_DIENSTE" == *" $name "* ]]; then
    # Baukontext: Dienst + lib/openslides-go + go.work (wie instanz.sh)
    kontext="$TMP_DIR/$v"
    mkdir -p "$kontext/lib"
    cp -a "$REPO_ROOT/$v/." "$kontext/"
    cp -a "$REPO_ROOT/lib/openslides-go" "$kontext/lib/"
    cp "$REPO_ROOT/dev/docker/workspaces/$name.work" "$kontext/$name.work"
    sed -i "1s/.*/$(head -n1 "$REPO_ROOT/go.work")/" "$kontext/$name.work"
    ziel=(--target prod-gowork)
  fi
  bild="$REG/openslides-$name:$TAG"
  info "Baue $bild"
  docker build "${ziel[@]}" --build-arg VERSION="$TAG" -t "$bild" "$kontext"
  if [[ "$PUSH" == 1 ]]; then
    info "Lade $bild hoch"
    docker push "$bild"
  fi
}

if [[ $# -eq 0 ]]; then set -- "${ALLE[@]}"; fi
for dienst in "$@"; do baue "$dienst"; done
info "Fertig. In Dokploy OS_TAG=$TAG setzen und neu deployen."
