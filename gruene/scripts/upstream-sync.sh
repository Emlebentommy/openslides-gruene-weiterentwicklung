#!/usr/bin/env bash
#
# upstream-sync.sh – übernimmt einen offiziellen OpenSlides-Release in den
# Branch "upstream" dieses Repos.
#
# Der Branch "upstream" enthält ausschließlich unveränderte OpenSlides-Stände,
# einen Commit pro Release. Alle Submodule (Client, Backend, …) sind darin als
# normale Verzeichnisse eingebettet. Unsere eigenen Weiterentwicklungen liegen
# auf "main". Ein Update auf eine neue OpenSlides-Version ist damit:
#
#     gruene/scripts/upstream-sync.sh 4.3.10
#     git checkout main && git merge upstream
#
# Entfernt werden beim Import nur:
#   - Git-Metadaten (.git, .gitmodules), damit alles in einem Repo liegt
#   - .github/workflows im Wurzelverzeichnis, weil die Upstream-Workflows
#     (Image-Build, Projekt-Automatisierung) in diesem Repo nicht laufen sollen
#
set -euo pipefail

UPSTREAM_URL="${OPENSLIDES_UPSTREAM_URL:-https://github.com/OpenSlides/OpenSlides.git}"
BRANCH="${UPSTREAM_BRANCH:-upstream}"

usage() {
  cat <<EOF
Aufruf: $(basename "$0") <version>

Lädt den OpenSlides-Release <version> (z. B. 4.3.10) inklusive aller Submodule
und legt ihn als neuen Commit im Branch "$BRANCH" ab. Der aktuell ausgecheckte
Branch und das Arbeitsverzeichnis werden dabei nicht verändert.

Verfügbare Versionen:  git ls-remote --tags $UPSTREAM_URL
EOF
}

if [[ $# -ne 1 || "$1" == -* ]]; then
  usage
  [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]] && exit 0
  exit 1
fi
TAG="$1"

GIT_DIR_ABS="$(git rev-parse --absolute-git-dir)"
g() { git --git-dir="$GIT_DIR_ABS" "$@"; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "==> Lade OpenSlides $TAG inklusive aller Submodule …"
git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$TAG" "$UPSTREAM_URL" "$WORK/src"
git -C "$WORK/src" -c advice.detachedHead=false \
  submodule update --quiet --init --recursive --depth 1 --jobs 8

MAIN_SHA="$(git -C "$WORK/src" rev-parse HEAD)"
SUBMODULE_LIST="$(git -C "$WORK/src" submodule status --recursive | awk '{ sub(/^[-+ U]/, "", $1); printf "  %-45s %s\n", $2, $1 }')"

echo "==> Entferne Git-Metadaten …"
find "$WORK/src" -name .git -prune -exec rm -rf {} +
find "$WORK/src" -name .gitmodules -type f -delete
rm -rf "$WORK/src/.github/workflows"

echo "==> Erzeuge Snapshot-Commit …"
# Eigener Index und eigenes Arbeitsverzeichnis: das Repo-Arbeitsverzeichnis
# bleibt unberührt. --force, weil die .gitignore-Dateien von OpenSlides sonst
# Teile des Quellcodes (z. B. openslides-client/client) ausblenden würden.
export GIT_INDEX_FILE="$WORK/index"
git -C "$WORK/src" --git-dir="$GIT_DIR_ABS" --work-tree="$WORK/src" \
  -c core.autocrlf=false add --all --force .
TREE="$(g write-tree)"
unset GIT_INDEX_FILE

PARENT_ARGS=()
PARENT=""
if g rev-parse -q --verify "refs/heads/$BRANCH" >/dev/null; then
  PARENT="$(g rev-parse "refs/heads/$BRANCH")"
elif g rev-parse -q --verify "refs/remotes/origin/$BRANCH" >/dev/null; then
  PARENT="$(g rev-parse "refs/remotes/origin/$BRANCH")"
fi
if [[ -n "$PARENT" ]]; then
  if [[ "$(g rev-parse "$PARENT^{tree}")" == "$TREE" ]]; then
    echo "Branch \"$BRANCH\" enthält bereits genau diesen Stand – nichts zu tun."
    exit 0
  fi
  PARENT_ARGS=(-p "$PARENT")
fi

MESSAGE="Upstream: OpenSlides $TAG

Unveränderter Stand von $UPSTREAM_URL
(Tag $TAG, Commit $MAIN_SHA) mit eingebetteten Submodulen.
Entfernt wurden nur .git, .gitmodules und .github/workflows.

Eingebettete Submodule:
$SUBMODULE_LIST

Upstream-Snapshot: $TAG"

COMMIT="$(printf '%s\n' "$MESSAGE" | g commit-tree "$TREE" "${PARENT_ARGS[@]}")"
g update-ref -m "upstream-sync: OpenSlides $TAG" "refs/heads/$BRANCH" "$COMMIT"

echo
echo "Fertig: Branch \"$BRANCH\" steht jetzt auf OpenSlides $TAG ($(g rev-parse --short "$COMMIT"))."
echo
echo "Nächste Schritte:"
echo "  git push origin $BRANCH"
echo "  git checkout main"
echo "  git merge $BRANCH            # Konflikte gibt es nur, wo wir selbst etwas geändert haben"
echo "  gruene/scripts/instanz.sh aktualisieren"
