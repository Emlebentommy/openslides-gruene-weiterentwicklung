#!/usr/bin/env bash
#
# datenmodell.sh – erzeugt nach einer Änderung am Datenmodell alle
# abgeleiteten Dateien: SQL der Migration, Datenbankschema, Python-Modelle,
# meta-Kopien und Go-Code, dazu den _migration_index der Startdaten.
#
#   gruene/scripts/datenmodell.sh vorbereiten [<git-stand>]
#       VOR der Änderung: legt das Datenmodell aus <git-stand> (Standard:
#       HEAD) als Vergleichsbasis ab (…/migrations/previous_models, wird
#       nicht eingecheckt).
#   gruene/scripts/datenmodell.sh erzeugen
#       NACH der Änderung an openslides-backend/meta/collections/*.yml und
#       dem Anlegen des neuen Migrationsordners mig_09xx_gruene_…: erzeugt
#       alles Abgeleitete.
#   gruene/scripts/datenmodell.sh erzeugen --ohne-migration
#       Nur Schema, Modelle, meta-Kopien und Go-Code neu erzeugen, z. B. nach
#       einem Merge-Konflikt in diesen Dateien beim Upstream-Update.
#
# Ablauf und Regeln: gruene/docs/03-weiterentwickeln.md, "Änderungen am
# Datenmodell".
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
BACKEND="$REPO_ROOT/openslides-backend"
MIGRATIONEN="$BACKEND/openslides_backend/migrations/migrations"
VERGLEICHSBASIS="$BACKEND/openslides_backend/migrations/previous_models"
TESTUMGEBUNG="$REPO_ROOT/gruene/testumgebung/backend.yml"
DEV_IMAGE="openslides-backend-dev"
GO_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/gruene-go"

if [[ -t 1 ]]; then
  GRUEN=$'\e[32m'; GELB=$'\e[33m'; ROT=$'\e[31m'; FETT=$'\e[1m'; NORMAL=$'\e[0m'
else
  GRUEN=""; GELB=""; ROT=""; FETT=""; NORMAL=""
fi
info()    { printf '%s==>%s %s\n' "$GRUEN$FETT" "$NORMAL" "$*"; }
warnung() { printf '%sAchtung:%s %s\n' "$GELB$FETT" "$NORMAL" "$*" >&2; }
fehler()  { printf '%sFehler:%s %s\n' "$ROT$FETT" "$NORMAL" "$*" >&2; exit 1; }

# Führt einen Befehl im Entwicklungs-Image des Backends aus (Verzeichnis
# openslides-backend als /app, Dateien gehören danach dem eigenen Benutzer).
im_backend() {
  docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$BACKEND:/app" -w /app --entrypoint bash "$DEV_IMAGE" -c "$1"
}

# Der Ordner, in den der Generator schema_diff.sql schreibt: die höchste Nummer.
letzte_migration() {
  find "$MIGRATIONEN" -mindepth 1 -maxdepth 1 -type d -name 'mig_[0-9]*' -printf '%f\n' | sort | tail -n 1
}

cmd_vorbereiten() {
  local stand="${1:-HEAD}" tmp
  git -C "$REPO_ROOT" rev-parse --verify --quiet "$stand^{commit}" >/dev/null ||
    fehler "Unbekannter Git-Stand: $stand"
  tmp="$(mktemp -d)"
  git -C "$REPO_ROOT" archive "$stand" \
    openslides-backend/meta/collections openslides-backend/meta/collection-meta.yml |
    tar -x -C "$tmp"
  rm -rf "$VERGLEICHSBASIS"
  mkdir -p "$VERGLEICHSBASIS"
  mv "$tmp/openslides-backend/meta/collections" "$VERGLEICHSBASIS/collections"
  mv "$tmp/openslides-backend/meta/collection-meta.yml" "$VERGLEICHSBASIS/collection-meta.yml"
  git -C "$REPO_ROOT" rev-parse "$stand^{commit}" > "$VERGLEICHSBASIS/stand"
  rm -rf "$tmp"
  info "Vergleichsbasis angelegt: Datenmodell aus $stand ($(git -C "$REPO_ROOT" rev-parse --short "$stand"))."
  if ! git -C "$REPO_ROOT" diff --quiet "$stand" -- openslides-backend/meta/collections; then
    warnung "openslides-backend/meta/collections weicht schon von $stand ab.
  Die Vergleichsbasis ist trotzdem der Stand $stand."
  fi
  echo "Jetzt openslides-backend/meta/collections/*.yml ändern, den Migrationsordner anlegen"
  echo "und danach: $0 erzeugen"
}

# Schritt 1: SQL der neuen Migration erzeugen (in den Ordner mit der höchsten Nummer).
sql_der_migration_erzeugen() {
  local ordner ausgabe rc=0
  [[ -d "$VERGLEICHSBASIS/collections" ]] ||
    fehler "Keine Vergleichsbasis. Vor der Änderung am Datenmodell: $0 vorbereiten"
  ordner="$(letzte_migration)"
  [[ "$ordner" =~ ^mig_09[0-9][0-9]_gruene_ ]] ||
    fehler "Der Migrationsordner mit der höchsten Nummer ist $ordner.
  Eigene Migrationen liegen im Bereich mig_0900_gruene_… bis mig_0999_gruene_….
  Bitte zuerst den neuen Ordner samt migration.py anlegen."
  if git -C "$REPO_ROOT" cat-file -e "HEAD:openslides-backend/openslides_backend/migrations/migrations/$ordner/schema_diff.sql" 2>/dev/null; then
    fehler "$ordner ist schon eingecheckt. Der Generator würde dessen schema_diff.sql
  überschreiben. Für eine neue Änderung zuerst einen neuen Ordner mig_09xx_gruene_… anlegen."
  fi
  [[ -f "$MIGRATIONEN/$ordner/migration.py" ]] ||
    fehler "$ordner/migration.py fehlt (Vorlage: ein vorhandener Ordner mig_09xx_gruene_…)."

  info "1/5 SQL der Migration ($ordner/schema_diff.sql) …"
  ausgabe="$(im_backend 'python openslides_backend/migrations/sql_diff_generator.py' 2>&1)" || rc=$?
  if [[ $rc -ne 0 ]]; then
    printf '%s\n' "$ausgabe"
    if [[ "$ausgabe" == *"Diff control still contains"* ]]; then
      warnung "Der Generator meldet nicht übersetzte Unterschiede (siehe oben).
  Betrifft das nur restriction_mode oder andere Angaben ohne Wirkung auf die
  Datenbank, ist das in Ordnung. Sonst schema_diff.sql von Hand ergänzen."
    else
      fehler "sql_diff_generator.py ist fehlgeschlagen."
    fi
  fi
  echo "    Bitte prüfen: ${MIGRATIONEN#"$REPO_ROOT"/}/$ordner/schema_diff.sql"
}

# Schritt 1b: Die Startdaten (data/initial-data.json für neue Instanzen,
# data/example-data.json für den Entwicklungsmodus) geben in
# "_migration_index" ihren Migrationsstand an. Der Backend-Test
# test_play_with_migrations verlangt dort die höchste Migrationsnummer.
# OpenSlides erhöht den Wert mit jeder eigenen Migration: Bei einem
# Merge-Konflikt in dieser Zeile die höhere Nummer behalten.
startdaten_migrationsindex_setzen() {
  local muster='^([[:space:]]*"_migration_index":[[:space:]]*)[0-9]+' nummer datei
  [[ "$(letzte_migration)" =~ ^mig_([0-9]{4})_ ]] ||
    fehler "Die höchste Migrationsnummer ist nicht lesbar: $(letzte_migration)"
  nummer=$((10#${BASH_REMATCH[1]}))
  for datei in "$BACKEND/data/initial-data.json" "$BACKEND/data/example-data.json"; do
    [[ "$(grep -cE "$muster" "$datei")" == 1 ]] ||
      fehler "${datei#"$REPO_ROOT"/}: keine eindeutige Zeile \"_migration_index\" (Merge-Konflikt?)."
    sed -i -E "s/$muster/\1$nummer/" "$datei"
  done
  echo "    Startdaten: _migration_index $nummer (data/initial-data.json, data/example-data.json)"
}

# Schritt 2b: Der Generator vergisst bei neuen n:m-Beziehungen manchmal die
# View einer Seite. views-pruefen.py vergleicht das Schema vor und nach der
# Änderung und ergänzt fehlende Views in schema_diff.sql.
views_der_migration_pruefen() {
  local ordner stand alt rc=0
  command -v python3 >/dev/null || fehler "python3 fehlt (Paket python3)."
  ordner="$(letzte_migration)"
  stand="$(cat "$VERGLEICHSBASIS/stand" 2>/dev/null || echo HEAD)"
  alt="$(mktemp)"
  if ! git -C "$REPO_ROOT" show "$stand:openslides-backend/meta/dev/sql/schema_relational.sql" > "$alt"; then
    rm -f "$alt"
    fehler "Das Datenbankschema aus $stand ist nicht lesbar."
  fi
  python3 "$REPO_ROOT/gruene/scripts/views-pruefen.py" "$alt" "$BACKEND/meta/dev/sql/schema_relational.sql" \
    "$MIGRATIONEN/$ordner/schema_diff.sql" --ergaenzen || rc=$?
  rm -f "$alt"
  [[ $rc -eq 0 ]] || fehler "Die Prüfung der Views ist fehlgeschlagen."
}

cmd_erzeugen() {
  local mit_migration=1 go_version
  case "${1:-}" in
    "") ;;
    --ohne-migration) mit_migration="" ;;
    *) fehler "Unbekannte Option: $1" ;;
  esac

  info "Baue bei Bedarf das Entwicklungs-Image des Backends …"
  docker compose -f "$TESTUMGEBUNG" build --quiet backend

  if [[ -n "$mit_migration" ]]; then
    sql_der_migration_erzeugen
  else
    info "1/5 SQL der Migration: übersprungen (--ohne-migration)."
  fi
  startdaten_migrationsindex_setzen

  info "2/5 Datenbankschema (meta/dev/sql/schema_relational.sql) …"
  im_backend 'make --no-print-directory -C meta/dev generate-relational-schema >/dev/null'
  if [[ -n "$mit_migration" ]]; then
    views_der_migration_pruefen
  fi

  info "3/5 Python-Modelle (openslides_backend/models/models.py) …"
  im_backend 'python cli/generate_models.py >/dev/null && black -q openslides_backend/models/models.py'

  info "4/5 meta-Kopien angleichen …"
  "$REPO_ROOT/gruene/scripts/meta-abgleichen.sh"

  info "5/5 Go-Code in lib/openslides-go …"
  go_version="$(awk '/^go /{ print $2; exit }' "$REPO_ROOT/lib/openslides-go/go.mod")"
  [[ "$go_version" =~ ^([0-9]+\.[0-9]+) ]] || fehler "Go-Version in lib/openslides-go/go.mod nicht lesbar."
  mkdir -p "$GO_CACHE"
  docker run --rm -u "$(id -u):$(id -g)" \
    -e GOCACHE=/tmp/go/cache -e GOPATH=/tmp/go -e GOFLAGS=-buildvcs=false \
    -v "$GO_CACHE:/tmp/go" -v "$REPO_ROOT/lib/openslides-go:/src" -w /src \
    "golang:${BASH_REMATCH[1]}-alpine" go generate ./...

  info "Fertig. Geänderte Dateien:"
  git -C "$REPO_ROOT" status --short -- openslides-backend lib/openslides-go \
    openslides-client/meta openslides-search-service/meta
  echo
  echo "Danach die Backend-Tests, z. B.:"
  echo "  gruene/scripts/backend-tests.sh tests/system/action/<sammlung> tests/system/migrations"
}

case "${1:-}" in
  vorbereiten) shift; cmd_vorbereiten "$@" ;;
  erzeugen) shift; cmd_erzeugen "$@" ;;
  *) sed -n '3,21p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
