#!/usr/bin/env bash
#
# instanz.sh – richtet die OpenSlides-Instanz auf der VM ein und verwaltet sie.
#
# Die Instanz (Passwörter, Zertifikat, docker-compose.yml, Sicherungen) liegt
# außerhalb des Repos in ~/openslides-instanz, damit keine Geheimnisse
# versehentlich eingecheckt werden.
#
# Dienste, deren Quellcode in diesem Repo gegenüber dem offiziellen
# OpenSlides-Stand verändert wurde, werden automatisch aus dem Quellcode
# gebaut. Alle anderen kommen als fertige offizielle Images von ghcr.io.
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
INSTANZ_DIR="${OPENSLIDES_INSTANZ_DIR:-$HOME/openslides-instanz}"
BASIS_KONFIG="$REPO_ROOT/gruene/instanz/config.yml"
GENERIERTE_KONFIG="$INSTANZ_DIR/.generiert.yml"
LOKALE_KONFIG="$INSTANZ_DIR/lokal.yml"
TEMPLATE="$REPO_ROOT/openslides-cli/contrib/docker-compose.yml.tmpl"
OSMANAGE="$INSTANZ_DIR/osmanage"
COMPOSE_DATEI="$INSTANZ_DIR/docker-compose.yml"

# Test-Postfach (Mailpit): Ist die Schalter-Datei da, kommt die Compose-Datei
# aus dem Repo zur erzeugten docker-compose.yml dazu.
TESTPOSTFACH_KONFIG="$REPO_ROOT/gruene/instanz/testpostfach.yml"
TESTPOSTFACH_SCHALTER="$INSTANZ_DIR/testpostfach-an"
TESTPOSTFACH_PASSWORT="$INSTANZ_DIR/secrets/testpostfach"
TESTPOSTFACH_HTPASSWD="$INSTANZ_DIR/secrets/testpostfach_htpasswd"
TESTPOSTFACH_PORT=8025

# Sherpa-Abgleich (Wunsch 3 und 6): Ein cron-Eintrag mit dieser Marke ruft
# alle 15 Minuten "sherpa-abgleich zeitplan" auf. Er gleicht die Teilnehmenden
# der Veranstaltungen mit Sherpa-Import (Berechtigungsgruppen) und die Admins
# der Gremien mit Sherpa-Rollen ab.
SHERPA_PROTOKOLL="$INSTANZ_DIR/sherpa-abgleich.log"
SHERPA_SPERRE="$INSTANZ_DIR/.sherpa-abgleich.lock"
SHERPA_CRON_MARKE="# gruene-sherpa-abgleich"

VERSION="$(tr -d '[:space:]' < "$REPO_ROOT/VERSION")"
OFFIZIELLE_REGISTRY="ghcr.io/openslides/openslides"
EIGENE_REGISTRY="gruene"
EIGENER_TAG="${VERSION}-gruene"

# Welche Dienste aus dem Quellcode gebaut werden:
#   auto  – alle, die sich vom offiziellen Stand unterscheiden (Standard)
#   alle  – alle Dienste
#   keine – keiner (nur offizielle Images)
#   oder eine Liste von Kurznamen, z. B. "client backend"
EIGENE_DIENSTE="${OPENSLIDES_EIGENE_DIENSTE:-auto}"

# Quellcode-Verzeichnis -> Dienste in der docker-compose.yml (feste Reihenfolge)
DIENST_VERZEICHNISSE=(
  openslides-proxy
  openslides-client
  openslides-backend
  openslides-auth-service
  openslides-autoupdate-service
  openslides-icc-service
  openslides-media-service
  openslides-projector-service
  openslides-search-service
  openslides-vote-service
)
# Go-Dienste, die die gemeinsame Bibliothek lib/openslides-go nutzen
GO_VERZEICHNISSE=(
  openslides-autoupdate-service
  openslides-icc-service
  openslides-projector-service
  openslides-search-service
  openslides-vote-service
)
declare -A COMPOSE_DIENSTE=(
  [openslides-proxy]="proxy"
  [openslides-client]="client"
  [openslides-backend]="backendAction backendPresenter backendManage"
  [openslides-auth-service]="auth"
  [openslides-autoupdate-service]="autoupdate"
  [openslides-icc-service]="icc"
  [openslides-media-service]="media"
  [openslides-projector-service]="projector"
  [openslides-search-service]="search"
  [openslides-vote-service]="vote"
)

# ---------------------------------------------------------------- Hilfen --

if [[ -t 1 ]]; then
  FETT=$'\e[1m'; GRUEN=$'\e[32m'; GELB=$'\e[33m'; ROT=$'\e[31m'; NORMAL=$'\e[0m'
else
  FETT=""; GRUEN=""; GELB=""; ROT=""; NORMAL=""
fi
info()   { printf '%s==>%s %s\n' "$GRUEN$FETT" "$NORMAL" "$*"; }
warnung(){ printf '%sAchtung:%s %s\n' "$GELB$FETT" "$NORMAL" "$*" >&2; }
fehler() { printf '%sFehler:%s %s\n' "$ROT$FETT" "$NORMAL" "$*" >&2; exit 1; }

kurzname() { local n="${1#openslides-}"; echo "${n%-service}"; }

TMP_DIR=""
trap 'if [[ -n "$TMP_DIR" ]]; then rm -rf "$TMP_DIR"; fi' EXIT

dc() {
  [[ -f "$COMPOSE_DATEI" ]] || fehler "Noch keine Instanz eingerichtet. Bitte zuerst: $0 start"
  local dateien=(-f "$COMPOSE_DATEI")
  if [[ -f "$TESTPOSTFACH_SCHALTER" ]]; then dateien+=(-f "$TESTPOSTFACH_KONFIG"); fi
  docker compose --project-directory "$INSTANZ_DIR" "${dateien[@]}" "$@"
}

pruefe_docker() {
  command -v docker >/dev/null || fehler "Docker ist nicht installiert. Bitte zuerst gruene/vm/vm-bootstrap.sh ausführen."
  docker info >/dev/null 2>&1 || fehler "Docker läuft nicht oder dein Benutzer darf es nicht nutzen.
  Tipp: einmal ab- und wieder anmelden (bzw. 'newgrp docker'), damit die Gruppe 'docker' greift."
  docker compose version >/dev/null 2>&1 || fehler "Das Docker-Compose-Plugin fehlt (Paket docker-compose-plugin)."
}

bestaetigen() {
  local frage="$1" antwort
  read -r -p "$frage Zum Fortfahren JA eingeben: " antwort
  [[ "$antwort" == "JA" ]] || fehler "Abgebrochen."
}

port_der_instanz() {
  grep -oE '[0-9.]+:[0-9]+:8000' "$COMPOSE_DATEI" 2>/dev/null | head -n1 | cut -d: -f2 || true
}

# ------------------------------------------------- geänderte Dienste --

upstream_snapshot() {
  git -C "$REPO_ROOT" rev-list -1 --grep='^Upstream-Snapshot: ' HEAD 2>/dev/null || true
}

verzeichnis_geaendert() {
  local verzeichnis="$1" snapshot="$2"
  git -C "$REPO_ROOT" diff --quiet "$snapshot" -- "$verzeichnis" || return 0
  [[ -n "$(git -C "$REPO_ROOT" ls-files --others --exclude-standard -- "$verzeichnis" | head -n1)" ]]
}

ist_go_dienst() {
  printf '%s\n' "${GO_VERZEICHNISSE[@]}" | grep -qx -- "$1"
}

# Wurde die gemeinsame Go-Bibliothek verändert? Dann müssen die Go-Dienste
# mit dieser lokalen Bibliothek gebaut werden statt mit der Version, die in
# ihrer go.mod steht (offizielles Vorgehen: dev/docker/build.sh --local-go).
lokale_go_bibliothek() {
  local snapshot
  snapshot="$(upstream_snapshot)"
  [[ -n "$snapshot" ]] && verzeichnis_geaendert lib/openslides-go "$snapshot"
}

# Gibt die Quellcode-Verzeichnisse aus, die selbst gebaut werden sollen.
eigene_verzeichnisse() {
  local v
  case "$EIGENE_DIENSTE" in
    keine) return 0 ;;
    alle) printf '%s\n' "${DIENST_VERZEICHNISSE[@]}"; return 0 ;;
    auto)
      local snapshot go_neu=""
      snapshot="$(upstream_snapshot)"
      if [[ -z "$snapshot" ]]; then
        warnung "Kein Upstream-Snapshot-Commit gefunden (flacher Klon?). Verwende nur offizielle Images."
        return 0
      fi
      if verzeichnis_geaendert lib/openslides-go "$snapshot"; then go_neu=1; fi
      for v in "${DIENST_VERZEICHNISSE[@]}"; do
        if verzeichnis_geaendert "$v" "$snapshot" || { [[ -n "$go_neu" ]] && ist_go_dienst "$v"; }; then
          echo "$v"
        fi
      done
      ;;
    *)
      local name gefunden
      for name in $EIGENE_DIENSTE; do
        gefunden=""
        for v in "${DIENST_VERZEICHNISSE[@]}"; do
          if [[ "$name" == "$v" || "$name" == "$(kurzname "$v")" ]]; then echo "$v"; gefunden=1; fi
        done
        [[ -n "$gefunden" ]] || fehler "Unbekannter Dienst in OPENSLIDES_EIGENE_DIENSTE: $name"
      done
      ;;
  esac
}

# Füllt das globale Array EIGENE (Abbruch bei Fehlern, z. B. unbekanntem Dienst).
eigene_verzeichnisse_lesen() {
  local liste
  liste="$(eigene_verzeichnisse)"
  EIGENE=()
  if [[ -n "$liste" ]]; then mapfile -t EIGENE <<< "$liste"; fi
}

pruefe_meta_kopien() {
  # Das Datenmodell (meta) liegt in mehreren Diensten als eigene Kopie vor.
  local referenz="$REPO_ROOT/openslides-backend/meta" kopie
  for kopie in openslides-client/meta openslides-search-service/meta lib/openslides-go/meta; do
    if ! diff -rq -x __pycache__ "$referenz" "$REPO_ROOT/$kopie" >/dev/null 2>&1; then
      warnung "$kopie unterscheidet sich von openslides-backend/meta. Änderungen am Datenmodell
  müssen in allen meta-Kopien gleich sein: gruene/scripts/meta-abgleichen.sh"
    fi
  done
}

# Baukontext für einen Go-Dienst mit lokaler lib/openslides-go zusammenstellen
# (Dienst + lib/ + go.work-Datei), passend zum Docker-Ziel "prod-gowork".
go_baukontext_vorbereiten() {
  local v="$1" kurz ziel
  kurz="$(kurzname "$v")"
  ziel="${INSTANZ_DIR:?}/.bau/$v"
  rm -rf "$ziel"
  mkdir -p "$ziel/lib"
  cp -a "$REPO_ROOT/$v/." "$ziel/"
  cp -a "$REPO_ROOT/lib/openslides-go" "$ziel/lib/"
  cp "$REPO_ROOT/dev/docker/workspaces/$kurz.work" "$ziel/$kurz.work"
  # Go-Version wie im offiziellen Makefile aus go.work übernehmen
  sed -i "1s/.*/$(head -n1 "$REPO_ROOT/go.work")/" "$ziel/$kurz.work"
  echo "$ziel"
}

# ------------------------------------------------------------ osmanage --

osmanage_bereitstellen() {
  # osmanage wird aus dem Quellcode in openslides-cli gebaut, passend zur Version im Repo.
  local stempel_datei="$INSTANZ_DIR/.osmanage-stand" stempel go_version
  stempel="$VERSION $(git -C "$REPO_ROOT" rev-parse HEAD:openslides-cli 2>/dev/null || echo unbekannt)"
  if [[ -x "$OSMANAGE" && -f "$stempel_datei" && "$(cat "$stempel_datei")" == "$stempel" ]]; then
    return 0
  fi
  go_version="$(awk '/^go /{ print $2; exit }' "$REPO_ROOT/openslides-cli/go.mod")"
  [[ "$go_version" =~ ^([0-9]+\.[0-9]+) ]] || fehler "Go-Version in openslides-cli/go.mod nicht lesbar."
  go_version="${BASH_REMATCH[1]}"
  info "Baue das Verwaltungswerkzeug osmanage (Go ${go_version}) …"
  docker run --rm \
    -v "$REPO_ROOT/openslides-cli:/src:ro" \
    -v "$INSTANZ_DIR:/out" \
    -v gruene-osmanage-go:/go \
    -e CGO_ENABLED=0 -e GOFLAGS=-buildvcs=false -e GOCACHE=/go/cache \
    -w /src "golang:${go_version}-alpine" \
    sh -c "go build -o /out/osmanage ./cmd/osmanage && chown $(id -u):$(id -g) /out/osmanage"
  echo "$stempel" > "$stempel_datei"
}

# -------------------------------------------------------- Konfiguration --

konfig_erzeugen() {
  mkdir -p "$INSTANZ_DIR"
  chmod 700 "$INSTANZ_DIR"
  osmanage_bereitstellen

  local v dienst kontext ziel_stufe lokal_go=""
  eigene_verzeichnisse_lesen
  if lokale_go_bibliothek; then lokal_go=1; fi
  rm -rf "${INSTANZ_DIR:?}/.bau"

  {
    echo "# Automatisch erzeugt von gruene/scripts/instanz.sh – Änderungen gehen verloren."
    echo "# Eigene Einstellungen gehören in $LOKALE_KONFIG."
    echo "defaults:"
    echo "  containerRegistry: $OFFIZIELLE_REGISTRY"
    echo "  tag: \"$VERSION\""
    if [[ ${#EIGENE[@]} -eq 0 ]]; then
      echo "services: {}"
    else
      echo "services:"
      for v in "${EIGENE[@]}"; do
        kontext="$REPO_ROOT/$v"
        ziel_stufe=""
        if [[ -n "$lokal_go" ]] && ist_go_dienst "$v"; then
          kontext="$(go_baukontext_vorbereiten "$v")"
          ziel_stufe="prod-gowork"
        fi
        for dienst in ${COMPOSE_DIENSTE[$v]}; do
          echo "  $dienst:"
          echo "    containerRegistry: $EIGENE_REGISTRY"
          echo "    tag: \"$EIGENER_TAG\""
          echo "    additionalContent:"
          echo "      build:"
          echo "        context: \"$kontext\""
          if [[ -n "$ziel_stufe" ]]; then echo "        target: $ziel_stufe"; fi
          echo "        args:"
          echo "          VERSION: \"$EIGENER_TAG\""
        done
      done
    fi
  } > "$GENERIERTE_KONFIG"

  local konfigs=(-c "$BASIS_KONFIG" -c "$GENERIERTE_KONFIG")
  [[ -f "$LOKALE_KONFIG" ]] && konfigs+=(-c "$LOKALE_KONFIG")

  # setup legt nur fehlende Geheimnisse/Zertifikate an und überschreibt nichts,
  # config --force erzeugt die docker-compose.yml immer neu.
  ( cd "$INSTANZ_DIR" &&
    "$OSMANAGE" setup "${konfigs[@]}" -t "$TEMPLATE" . >/dev/null &&
    "$OSMANAGE" config --force "${konfigs[@]}" -t "$TEMPLATE" . >/dev/null ) ||
    fehler "osmanage konnte die Konfiguration nicht erzeugen."

  if [[ ${#EIGENE[@]} -eq 0 ]]; then
    info "OpenSlides $VERSION – alle Dienste aus offiziellen Images."
  else
    info "OpenSlides $VERSION – selbst gebaut: $(for v in "${EIGENE[@]}"; do printf '%s ' "$(kurzname "$v")"; done)"
    if [[ -n "$lokal_go" ]]; then
      info "lib/openslides-go ist verändert – Go-Dienste werden mit dieser lokalen Bibliothek gebaut."
    fi
  fi
  pruefe_meta_kopien
}

# --------------------------------------------------------------- Befehle --

warte_bis_bereit() {
  local port="$1" _
  info "Warte, bis OpenSlides antwortet (beim ersten Start einige Minuten) …"
  for _ in $(seq 1 120); do
    if curl -sfk -o /dev/null "https://127.0.0.1:$port/system/action/health" &&
       curl -sfk -o /dev/null "https://127.0.0.1:$port/"; then
      return 0
    fi
    sleep 5
  done
  warnung "OpenSlides antwortet noch nicht. Status ansehen mit: $0 status / $0 logs"
  return 1
}

zugang_anzeigen() {
  local port ip
  port="$(port_der_instanz)"
  ip="$(hostname -I 2>/dev/null | awk '{ print $1 }')"
  echo
  echo "${FETT}OpenSlides läuft.${NORMAL}"
  echo "  In der VM:      https://localhost:${port}"
  if [[ "$ip" == 10.0.2.* ]]; then
    # Standardnetz von VirtualBox (NAT): erreichbar über die Port-Weiterleitung
    echo "  Vom PC aus:     https://localhost:${port} (VirtualBox-Port-Weiterleitung)"
  elif [[ -n "$ip" ]]; then
    echo "  Vom PC aus:     https://${ip}:${port}"
  fi
  echo "  Benutzername:   superadmin"
  echo "  Passwort:       $0 passwort"
  echo "  (Das Zertifikat ist selbst signiert – die Browser-Warnung einmal bestätigen.)"
  if [[ -f "$TESTPOSTFACH_SCHALTER" ]]; then
    echo "  Test-Postfach:  eingeschaltet, Zugang mit: $0 testpostfach"
  fi
}

cmd_start() {
  pruefe_docker
  konfig_erzeugen
  info "Lade offizielle Images …"
  dc pull --quiet --ignore-buildable
  info "Baue geänderte Dienste und starte alle Container …"
  dc up --detach --build --remove-orphans
  warte_bis_bereit "$(port_der_instanz)" && zugang_anzeigen
}

cmd_konfig() {
  pruefe_docker
  konfig_erzeugen
  info "Erzeugt: $COMPOSE_DATEI (nichts gestartet)."
}

cmd_stopp() {
  pruefe_docker
  dc down
  info "Gestoppt. Die Daten bleiben erhalten."
}

cmd_status() {
  pruefe_docker
  local v
  eigene_verzeichnisse_lesen
  echo "${FETT}Repo:${NORMAL}     $REPO_ROOT ($(git -C "$REPO_ROOT" rev-parse --abbrev-ref HEAD), $(git -C "$REPO_ROOT" rev-parse --short HEAD))"
  echo "${FETT}Version:${NORMAL}  OpenSlides $VERSION"
  echo "${FETT}Instanz:${NORMAL}  $INSTANZ_DIR"
  echo "${FETT}Dienste:${NORMAL}"
  for v in "${DIENST_VERZEICHNISSE[@]}"; do
    if printf '%s\n' "${EIGENE[@]}" | grep -qx -- "$v"; then
      printf '  %-12s %s\n' "$(kurzname "$v")" "selbst gebaut ($EIGENE_REGISTRY/…:$EIGENER_TAG)"
    else
      printf '  %-12s %s\n' "$(kurzname "$v")" "offizielles Image ($VERSION)"
    fi
  done
  echo
  if [[ -f "$COMPOSE_DATEI" ]]; then
    dc ps --format 'table {{.Service}}\t{{.Status}}'
  else
    echo "Noch keine Instanz eingerichtet. Starten mit: $0 start"
  fi
}

# Der Migrationsstand aus der Ausgabe von "migrations stats" (leer, wenn unbekannt).
migrationsindex() {
  sed -n '/^current_migration_index:/{s/^current_migration_index: *//p;q}'
}

cmd_aktualisieren() {
  local stats vorher nachher port _
  cmd_start
  info "Prüfe Datenbank-Migrationen …"
  stats="$( cd "$INSTANZ_DIR" && "$OSMANAGE" migrations stats 2>&1 )" || true
  printf '%s\n' "$stats"
  vorher="$(migrationsindex <<<"$stats")"
  ( cd "$INSTANZ_DIR" && "$OSMANAGE" migrations migrate ) ||
    warnung "Migration fehlgeschlagen – bitte '$0 logs backendManage' prüfen."
  # Die Go-Dienste lesen die Enum-Typen der Datenbank nur beim Start
  # (lib/openslides-go/datastore/flow_postgres.go, updateEnums). Legt eine
  # Migration einen neuen Typ an, stürzen sie beim ersten Datensatz damit ab
  # ("unsupported postgres type"). Deshalb nach jeder Migration neu starten.
  nachher="$( ( cd "$INSTANZ_DIR" && "$OSMANAGE" migrations stats 2>/dev/null ) | migrationsindex )" || true
  if [[ "$nachher" != "$vorher" ]]; then
    info "Starte die Go-Dienste neu, damit sie die neuen Datentypen kennen …"
    dc restart autoupdate icc projector search vote
    port="$(port_der_instanz)"
    for _ in $(seq 1 30); do
      curl -sfk -o /dev/null "https://127.0.0.1:$port/system/autoupdate/health" && break
      sleep 2
    done
  fi
}

cmd_logs() {
  pruefe_docker
  dc logs --follow --tail 200 "$@"
}

cmd_passwort() {
  local datei="$INSTANZ_DIR/secrets/superadmin"
  [[ -f "$datei" ]] || fehler "Noch keine Instanz eingerichtet. Bitte zuerst: $0 start"
  cat "$datei"; echo
}

cmd_sicherung() {
  pruefe_docker
  local zeit ziel tmp
  TMP_DIR="$(mktemp -d)"; tmp="$TMP_DIR"
  zeit="$(date +%Y-%m-%d_%H-%M-%S)"
  mkdir -p "$INSTANZ_DIR/sicherungen"
  chmod 700 "$INSTANZ_DIR/sicherungen"
  ziel="$INSTANZ_DIR/sicherungen/openslides-$zeit.tar.gz"
  info "Sichere Datenbank (inkl. hochgeladener Dateien) …"
  dc exec -T --user postgres postgres \
    pg_dump -U openslides --clean --if-exists openslides > "$tmp/datenbank.sql"
  cp -a "$INSTANZ_DIR/secrets" "$tmp/secrets"
  {
    echo "OpenSlides-Version: $VERSION"
    echo "Repo-Commit:        $(git -C "$REPO_ROOT" rev-parse HEAD)"
    echo "Erstellt:           $(date -Iseconds)"
  } > "$tmp/info.txt"
  ( umask 077 && tar -czf "$ziel" -C "$tmp" . )
  info "Sicherung erstellt: $ziel ($(du -h "$ziel" | cut -f1))"
}

cmd_wiederherstellen() {
  pruefe_docker
  local datei="${1:-}" tmp
  [[ -n "$datei" && -f "$datei" ]] || fehler "Aufruf: $0 wiederherstellen <sicherung.tar.gz>"
  TMP_DIR="$(mktemp -d)"; tmp="$TMP_DIR"
  tar -xzf "$datei" -C "$tmp" ./datenbank.sql ./info.txt 2>/dev/null ||
    tar -xzf "$datei" -C "$tmp" datenbank.sql info.txt
  cat "$tmp/info.txt" 2>/dev/null || true
  grep -q -- '^-- PostgreSQL database dump complete' "$tmp/datenbank.sql" ||
    fehler "Die Sicherung ist unvollständig (datenbank.sql bricht vor dem Ende ab). Die Datenbank bleibt unverändert."
  bestaetigen "Die aktuelle Datenbank wird durch diese Sicherung ERSETZT."
  info "Stoppe OpenSlides und spiele die Sicherung ein …"
  dc down
  dc up --detach postgres
  until dc exec -T --user postgres postgres pg_isready -U openslides >/dev/null 2>&1; do sleep 2; done
  # Die Datenbank wird neu angelegt. Die Sicherung räumt beim Einspielen nur
  # Objekte ab, die sie kennt. Tabellen einer neueren Migration (z. B. nach
  # einem misslungenen Update) blieben sonst stehen und blockieren das
  # Einspielen.
  dc exec -T --user postgres postgres psql -q -v ON_ERROR_STOP=1 -U openslides -d postgres \
    -c 'DROP DATABASE IF EXISTS openslides WITH (FORCE)' -c 'CREATE DATABASE openslides OWNER openslides'
  dc exec -T --user postgres postgres psql -q -v ON_ERROR_STOP=1 -U openslides openslides < "$tmp/datenbank.sql" >/dev/null
  info "Datenbank wiederhergestellt. Starte OpenSlides …"
  cmd_start
}

cmd_zuruecksetzen() {
  pruefe_docker
  bestaetigen "ALLE Daten dieser Instanz (Datenbank, Dateien) werden gelöscht."
  dc down --volumes
  info "Instanz geleert. Beim nächsten '$0 start' wird sie neu angelegt (Passwort bleibt gleich)."
}

# ------------------------------------------------------ Test-Postfach --

testpostfach_zugang_anlegen() {
  if [[ -s "$TESTPOSTFACH_PASSWORT" && -s "$TESTPOSTFACH_HTPASSWD" ]]; then return 0; fi
  command -v openssl >/dev/null || fehler "openssl fehlt (Paket openssl)."
  local passwort pruefsumme
  passwort="$(openssl rand -base64 32 | tr -dc 'A-Za-z0-9')"
  passwort="${passwort:0:20}"
  pruefsumme="$(printf '%s\n' "$passwort" | openssl passwd -6 -stdin)"
  (
    umask 077
    printf '%s\n' "$passwort" > "$TESTPOSTFACH_PASSWORT"
    printf 'testpostfach:%s\n' "$pruefsumme" > "$TESTPOSTFACH_HTPASSWD"
  )
}

openslides_laeuft() {
  [[ -n "$(dc ps --quiet backendAction 2>/dev/null)" ]]
}

testpostfach_anzeigen() {
  local ip
  if [[ ! -f "$TESTPOSTFACH_SCHALTER" ]]; then
    echo "Das Test-Postfach ist aus. Einschalten mit: $0 testpostfach an"
    return 0
  fi
  ip="$(hostname -I 2>/dev/null | awk '{ print $1 }')"
  echo
  echo "${FETT}Test-Postfach (Mailpit)${NORMAL}: Alle E-Mails von OpenSlides landen hier."
  echo "  In der VM:      https://localhost:${TESTPOSTFACH_PORT}"
  if [[ "$ip" == 10.0.2.* ]]; then
    echo "  Vom PC aus:     https://localhost:${TESTPOSTFACH_PORT} (braucht eine eigene Port-Weiterleitung)"
  elif [[ -n "$ip" ]]; then
    echo "  Vom PC aus:     https://${ip}:${TESTPOSTFACH_PORT}"
  fi
  echo "  Benutzername:   testpostfach"
  echo "  Passwort:       $0 testpostfach passwort"
}

cmd_testpostfach() {
  case "${1:-}" in
    an)
      pruefe_docker
      [[ -f "$COMPOSE_DATEI" ]] || fehler "Noch keine Instanz eingerichtet. Bitte zuerst: $0 start"
      testpostfach_zugang_anlegen
      touch "$TESTPOSTFACH_SCHALTER"
      if openslides_laeuft; then
        info "Starte das Test-Postfach und leite die E-Mails von OpenSlides dorthin um …"
        dc up --detach --remove-orphans
      else
        info "Eingeschaltet. Das Test-Postfach startet mit dem nächsten '$0 start'."
      fi
      testpostfach_anzeigen
      ;;
    aus)
      pruefe_docker
      if [[ -f "$TESTPOSTFACH_SCHALTER" ]]; then
        rm -f "$TESTPOSTFACH_SCHALTER"
        if openslides_laeuft; then
          info "Entferne das Test-Postfach …"
          dc up --detach --remove-orphans
        fi
      fi
      info "Test-Postfach aus. E-Mails gehen wieder an den Server aus lokal.yml (falls eingetragen)."
      ;;
    passwort)
      [[ -f "$TESTPOSTFACH_PASSWORT" ]] ||
        fehler "Noch kein Test-Postfach eingerichtet. Bitte zuerst: $0 testpostfach an"
      cat "$TESTPOSTFACH_PASSWORT"
      ;;
    "") testpostfach_anzeigen ;;
    *) fehler "Aufruf: $0 testpostfach [an|aus|passwort]" ;;
  esac
}

# ---------------------------------------------------- Sherpa-Abgleich --

sherpa_cron_zeile() {
  printf "*/15 * * * * OPENSLIDES_INSTANZ_DIR='%s' '%s' sherpa-abgleich zeitplan %s\n" \
    "$INSTANZ_DIR" "$REPO_ROOT/gruene/scripts/instanz.sh" "$SHERPA_CRON_MARKE"
}

sherpa_cron_aktiv() {
  crontab -l 2>/dev/null | grep -qF "$SHERPA_CRON_MARKE"
}

# Alle anderen Einträge der crontab, ohne den des Sherpa-Abgleichs
sherpa_cron_rest() {
  crontab -l 2>/dev/null | grep -vF "$SHERPA_CRON_MARKE" || true
}

# Aktive (nicht archivierte) Veranstaltungen mit mindestens einer
# Berechtigungsgruppe des Sherpa-Imports oder mit Teilnehmenden, die der
# Abgleich gebracht hat (Ä7). Ohne Berechtigungsgruppe nimmt der Abgleich
# diese Teilnehmenden einmal heraus, z. B. nachdem die Migration 0913 Regeln
# mit Geschlecht gelöscht hat.
sherpa_veranstaltungen() {
  dc exec -T --user postgres postgres psql -U openslides -d openslides -At -v ON_ERROR_STOP=1 -c \
    "SELECT m.id FROM meeting_t m
      WHERE m.is_active_in_organization_id IS NOT NULL
        AND (EXISTS (SELECT 1 FROM gruene_sherpa_rule_t r WHERE r.meeting_id = m.id)
             OR EXISTS (SELECT 1 FROM nm_group_gsmui_meeting_user_t n
                          JOIN meeting_user_t mu ON mu.id = n.meeting_user_id
                         WHERE mu.meeting_id = m.id))
      ORDER BY 1"
}

# Gremien mit Sherpa-Rollen oder mit Admins, die der Abgleich gesetzt hat
# (Wunsch 6). Ohne Rollen nimmt der Abgleich diese Admins einmal weg.
sherpa_gremien() {
  dc exec -T --user postgres postgres psql -U openslides -d openslides -At -v ON_ERROR_STOP=1 -c \
    "SELECT id FROM committee_t
      WHERE cardinality(gruene_sherpa_manager_roles) > 0
         OR cardinality(gruene_sherpa_manager_ids) > 0
      ORDER BY 1"
}

sherpa_abgleich_jetzt() {
  pruefe_docker
  [[ -f "$COMPOSE_DATEI" ]] || fehler "Noch keine Instanz eingerichtet. Bitte zuerst: $0 start"
  if ! openslides_laeuft; then
    warnung "OpenSlides läuft nicht. Kein Abgleich."
    return 0
  fi
  [[ -x "$OSMANAGE" ]] || fehler "osmanage fehlt noch. Bitte zuerst: $0 start"
  local ids id fehlgeschlagen=0
  ids="$(sherpa_veranstaltungen)" ||
    fehler "Die Veranstaltungen mit Sherpa-Import konnten nicht gelesen werden."
  [[ -n "$ids" ]] || info "Keine aktive Veranstaltung mit Sherpa-Import."
  for id in $ids; do
    [[ "$id" =~ ^[0-9]+$ ]] || continue
    info "Gleiche Veranstaltung $id mit Sherpa ab …"
    if ! ( cd "$INSTANZ_DIR" && "$OSMANAGE" action meeting.gruene_sherpa_sync "[{\"id\": $id}]" ); then
      warnung "Der Abgleich der Veranstaltung $id ist fehlgeschlagen."
      fehlgeschlagen=$((fehlgeschlagen + 1))
    fi
  done
  if ids="$(sherpa_gremien)"; then
    [[ -n "$ids" ]] || info "Kein Gremium mit Sherpa-Rollen."
    for id in $ids; do
      [[ "$id" =~ ^[0-9]+$ ]] || continue
      info "Gleiche die Admins von Gremium $id mit Sherpa ab …"
      if ! ( cd "$INSTANZ_DIR" && "$OSMANAGE" action committee.gruene_sherpa_sync "[{\"id\": $id}]" ); then
        warnung "Der Abgleich der Admins von Gremium $id ist fehlgeschlagen."
        fehlgeschlagen=$((fehlgeschlagen + 1))
      fi
    done
  else
    warnung "Die Gremien mit Sherpa-Rollen konnten nicht gelesen werden."
    fehlgeschlagen=$((fehlgeschlagen + 1))
  fi
  (( fehlgeschlagen == 0 ))
}

# Aufruf aus cron: schreibt ins Protokoll, läuft nie doppelt.
sherpa_abgleich_zeitplan() {
  [[ -d "$INSTANZ_DIR" ]] || exit 0
  if [[ -f "$SHERPA_PROTOKOLL" ]] && (( $(wc -l < "$SHERPA_PROTOKOLL") > 5000 )); then
    tail -n 2000 "$SHERPA_PROTOKOLL" > "$SHERPA_PROTOKOLL.neu" && mv "$SHERPA_PROTOKOLL.neu" "$SHERPA_PROTOKOLL"
  fi
  exec 9> "$SHERPA_SPERRE"
  flock -n 9 || exit 0
  {
    echo "=== $(date -Iseconds) ==="
    sherpa_abgleich_jetzt
  } >> "$SHERPA_PROTOKOLL" 2>&1
}

cmd_sherpa_abgleich() {
  case "${1:-}" in
    an)
      command -v crontab >/dev/null || fehler "crontab fehlt (Paket cron)."
      [[ -f "$COMPOSE_DATEI" ]] || fehler "Noch keine Instanz eingerichtet. Bitte zuerst: $0 start"
      { sherpa_cron_rest; sherpa_cron_zeile; } | crontab -
      info "Sherpa-Abgleich eingeschaltet: alle 15 Minuten für alle aktiven Veranstaltungen mit Regeln und alle Gremien mit Sherpa-Rollen."
      echo "Protokoll: $SHERPA_PROTOKOLL"
      ;;
    aus)
      command -v crontab >/dev/null || fehler "crontab fehlt (Paket cron)."
      if sherpa_cron_aktiv; then
        sherpa_cron_rest | crontab -
      fi
      info "Zeitgesteuerter Sherpa-Abgleich aus. Von Hand: $0 sherpa-abgleich jetzt"
      ;;
    jetzt)
      sherpa_abgleich_jetzt
      ;;
    zeitplan)
      sherpa_abgleich_zeitplan
      ;;
    "")
      if sherpa_cron_aktiv; then
        echo "Der Sherpa-Abgleich läuft alle 15 Minuten (ausschalten: $0 sherpa-abgleich aus)."
      else
        echo "Der zeitgesteuerte Sherpa-Abgleich ist aus (einschalten: $0 sherpa-abgleich an)."
      fi
      if [[ -f "$SHERPA_PROTOKOLL" ]]; then
        echo
        echo "Letzte Einträge aus $SHERPA_PROTOKOLL:"
        tail -n 15 "$SHERPA_PROTOKOLL"
      fi
      ;;
    *) fehler "Aufruf: $0 sherpa-abgleich [an|aus|jetzt]" ;;
  esac
}

cmd_osmanage() {
  [[ -x "$OSMANAGE" ]] || fehler "osmanage fehlt noch. Bitte zuerst: $0 start"
  cd "$INSTANZ_DIR" && exec "$OSMANAGE" "$@"
}

hilfe() {
  cat <<EOF
${FETT}Aufruf:${NORMAL} $(basename "$0") <befehl> [argumente]

${FETT}Befehle:${NORMAL}
  start                    Konfiguration erzeugen, geänderte Dienste bauen, alles starten
  stopp                    Alle Container stoppen (Daten bleiben erhalten)
  neustart                 stopp + start
  konfig                   Nur die docker-compose.yml neu erzeugen (nichts starten)
  status                   Version, Herkunft der Dienste und Container-Zustand anzeigen
  logs [dienst …]          Protokolle verfolgen (Strg+C beendet), z. B.: logs backendAction
  passwort                 Passwort des Benutzers "superadmin" anzeigen
  aktualisieren            Nach "git pull" oder Upstream-Update: neu bauen, starten, migrieren
  sicherung                Datenbank sichern nach $INSTANZ_DIR/sicherungen/
  wiederherstellen <datei> Datenbank aus einer Sicherung zurückspielen
  zuruecksetzen            ALLE Daten löschen (fragt nach)
  testpostfach [an|aus]    Test-Postfach für E-Mails (Mailpit): ein-/ausschalten, Zugang anzeigen
  testpostfach passwort    Passwort der Weboberfläche des Test-Postfachs anzeigen
  sherpa-abgleich [an|aus] Sherpa-Import und -Rollen alle 15 Minuten abgleichen (cron): ein-/ausschalten, Stand anzeigen
  sherpa-abgleich jetzt    Veranstaltungen mit Sherpa-Import und Gremien mit Sherpa-Rollen sofort abgleichen
  osmanage <…>             OpenSlides-Verwaltungswerkzeug aufrufen, z. B.: osmanage --help

${FETT}Umgebungsvariablen:${NORMAL}
  OPENSLIDES_INSTANZ_DIR     Ort der Instanz (Standard: ~/openslides-instanz)
  OPENSLIDES_EIGENE_DIENSTE  auto (Standard) | alle | keine | Liste, z. B. "client backend"
EOF
}

befehl="${1:-hilfe}"
[[ $# -gt 0 ]] && shift
case "$befehl" in
  start)            cmd_start ;;
  stopp|stop)       cmd_stopp ;;
  neustart|restart) cmd_stopp; cmd_start ;;
  konfig)           cmd_konfig ;;
  status)           cmd_status ;;
  logs)             cmd_logs "$@" ;;
  passwort)         cmd_passwort ;;
  aktualisieren|update) cmd_aktualisieren ;;
  sicherung|backup) cmd_sicherung ;;
  wiederherstellen|restore) cmd_wiederherstellen "$@" ;;
  zuruecksetzen)    cmd_zuruecksetzen ;;
  testpostfach)     cmd_testpostfach "$@" ;;
  sherpa-abgleich)  cmd_sherpa_abgleich "$@" ;;
  osmanage)         cmd_osmanage "$@" ;;
  hilfe|help|-h|--help) hilfe ;;
  *) hilfe; exit 1 ;;
esac
