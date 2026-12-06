#!/usr/bin/env bash
#
# vm-bootstrap.sh – bereitet eine frische Ubuntu-Server-VM (24.04 LTS) für
# OpenSlides vor:
#   - Docker Engine mit Compose- und Buildx-Plugin aus dem offiziellen Docker-Repo
#   - git, make, curl, openssl, jq
#   - Log-Rotation für Docker, Auslagerungsdatei bei wenig Arbeitsspeicher
#   - dieses Repo nach ~/openslides-gruene-weiterentwicklung klonen
#
# Aufruf in der VM als normaler Benutzer (mit sudo-Rechten):
#   bash vm-bootstrap.sh
# oder als root für einen bestimmten Benutzer (so macht es cloud-init):
#   BENUTZER=ubuntu bash vm-bootstrap.sh
#
# Das Skript kann gefahrlos mehrfach ausgeführt werden.
#
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/Emlebentommy/openslides-gruene-weiterentwicklung.git}"
REPO_BRANCH="${REPO_BRANCH:-main}"

if [[ $EUID -eq 0 ]]; then
  SUDO=()
  BENUTZER="${BENUTZER:-${SUDO_USER:-}}"
  [[ -n "$BENUTZER" && "$BENUTZER" != root ]] ||
    { echo "Als root bitte den Zielbenutzer angeben: BENUTZER=<name> bash $0" >&2; exit 1; }
else
  SUDO=(sudo)
  BENUTZER="$USER"
fi
HEIMAT="$(getent passwd "$BENUTZER" | cut -d: -f6)"
REPO_DIR="${REPO_DIR:-$HEIMAT/openslides-gruene-weiterentwicklung}"

als_benutzer() {
  if [[ "$(id -un)" == "$BENUTZER" ]]; then "$@"; else "${SUDO[@]}" sudo -u "$BENUTZER" -H "$@"; fi
}
info() { printf '\e[1;32m==>\e[0m %s\n' "$*"; }

# shellcheck source=/dev/null
. /etc/os-release
if [[ "${ID:-}" != ubuntu ]]; then
  echo "Dieses Skript ist für Ubuntu gedacht (gefunden: ${PRETTY_NAME:-unbekannt})." >&2
  exit 1
fi

info "Installiere Grundpakete …"
"${SUDO[@]}" apt-get update -q
"${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y -q \
  ca-certificates curl git make openssl jq

if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  info "Installiere Docker aus dem offiziellen Docker-Repository …"
  "${SUDO[@]}" install -m 0755 -d /etc/apt/keyrings
  "${SUDO[@]}" curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  "${SUDO[@]}" chmod a+r /etc/apt/keyrings/docker.asc
  "${SUDO[@]}" tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF
  "${SUDO[@]}" apt-get update -q
  "${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y -q \
    docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
else
  info "Docker ist bereits installiert."
fi

if [[ ! -f /etc/docker/daemon.json ]]; then
  info "Begrenze die Größe der Docker-Protokolle …"
  "${SUDO[@]}" mkdir -p /etc/docker
  echo '{ "log-driver": "local" }' | "${SUDO[@]}" tee /etc/docker/daemon.json >/dev/null
  "${SUDO[@]}" systemctl restart docker
fi
"${SUDO[@]}" systemctl enable --now docker >/dev/null 2>&1 || true

if ! id -nG "$BENUTZER" | tr ' ' '\n' | grep -qx docker; then
  info "Erlaube $BENUTZER die Nutzung von Docker (Gruppe docker) …"
  "${SUDO[@]}" usermod -aG docker "$BENUTZER"
  NEU_ANMELDEN=1
fi

# Der Bau des OpenSlides-Clients (Angular) braucht viel Arbeitsspeicher.
ram_mb="$(awk '/MemTotal/ { print int($2 / 1024) }' /proc/meminfo)"
if [[ -z "$(swapon --show --noheadings)" && "$ram_mb" -lt 12000 && ! -f /swapfile ]]; then
  info "Lege eine Auslagerungsdatei (4 GB) an, weil nur ${ram_mb} MB RAM vorhanden sind …"
  "${SUDO[@]}" fallocate -l 4G /swapfile
  "${SUDO[@]}" chmod 600 /swapfile
  "${SUDO[@]}" mkswap /swapfile >/dev/null
  "${SUDO[@]}" swapon /swapfile
  echo '/swapfile none swap sw 0 0' | "${SUDO[@]}" tee -a /etc/fstab >/dev/null
fi

if [[ -d "$REPO_DIR/.git" ]]; then
  info "Repo ist bereits vorhanden: $REPO_DIR"
else
  info "Klone $REPO_URL nach $REPO_DIR …"
  als_benutzer git clone --branch "$REPO_BRANCH" "$REPO_URL" "$REPO_DIR"
fi

echo
info "Die VM ist vorbereitet."
echo
if [[ -n "${NEU_ANMELDEN:-}" ]]; then
  echo "  1. Einmal ab- und wieder anmelden (exit, dann neu verbinden),"
  echo "     damit die Docker-Berechtigung greift."
  echo "  2. OpenSlides starten:"
else
  echo "  OpenSlides starten:"
fi
echo "       cd $REPO_DIR"
echo "       gruene/scripts/instanz.sh start"
