#!/usr/bin/env bash
#
# backend-tests.sh – führt die Tests des Backends (pytest) in Docker aus.
#
# Anders als "make run-tests" in openslides-backend werden Backend und
# Auth-Dienst aus diesem Repo gebaut, und es werden keine Ports belegt. Die
# Tests laufen also auch, während die Instanz läuft.
#
#   gruene/scripts/backend-tests.sh                                  # alle Tests (lange)
#   gruene/scripts/backend-tests.sh tests/system/action/speaker      # ein Verzeichnis
#   gruene/scripts/backend-tests.sh -k speaking_time tests/system/action/speaker
#
# Alle Argumente gehen unverändert an pytest.
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
COMPOSE_DATEI="$REPO_ROOT/gruene/testumgebung/backend.yml"

USER_ID="$(id -u)"
GROUP_ID="$(id -g)"
export USER_ID GROUP_ID

dc() { docker compose -f "$COMPOSE_DATEI" "$@"; }

trap 'dc down --volumes --remove-orphans >/dev/null 2>&1 || true' EXIT

echo "==> Baue Testumgebung (beim ersten Mal einige Minuten) …"
dc build --quiet
echo "==> Starte Datenbank, Redis und Auth-Dienst …"
dc up --detach --quiet-pull
dc exec -T backend scripts/wait.sh auth 9004
echo "==> Starte pytest …"
dc exec -T backend ./entrypoint.sh pytest "$@"
