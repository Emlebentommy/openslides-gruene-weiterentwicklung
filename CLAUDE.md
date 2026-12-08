# Notes for Claude Code

This repo is a fork of OpenSlides 4 for Bündnis 90/Die Grünen. The OpenSlides
main repo has its submodules vendored in. User-facing docs are in German
(`.github/README.md`, `gruene/docs/`). Write German for anything users read.

## Layout

- Repo root: the OpenSlides main repo (`Makefile`, `dev/`, `VERSION`, …) as of
  the version in `VERSION`.
- `openslides-*/`, `lib/openslides-go/`: the former submodules, vendored as
  plain directories. Each one contains its own `meta/` copy where upstream has
  one. The data model lives in `*/meta/collections/*.yml`. Keep all meta copies
  identical with `gruene/scripts/meta-abgleichen.sh`.
- `gruene/`: our own tooling and docs. Upstream never touches it.
  - `scripts/instanz.sh`: runs the instance on the VM. It builds only the
    services that differ from the latest upstream snapshot and uses official
    images for the rest.
  - `scripts/upstream-sync.sh <tag>`: imports an upstream release as a
    snapshot commit on branch `upstream`.
  - `scripts/datenmodell.sh`: regenerates everything derived from the data
    model (migration SQL, relational schema, `models.py`, meta copies, Go
    code). Run `vorbereiten` before editing the yml, `erzeugen` after.
    `erzeugen` also runs `views-pruefen.py`, which adds database views that
    the upstream generator forgot to the new `schema_diff.sql`.
  - `scripts/backend-tests.sh [pytest args]`: backend tests in their own
    compose project (`testumgebung/backend.yml`), no published ports.
  - `instanz/testpostfach.yml`: Mailpit test mailbox for all emails of the
    instance, switched on with `instanz.sh testpostfach an` (web UI on port
    8025, password via `instanz.sh testpostfach passwort`).
  - `vm/`: VM bootstrap (`vm-bootstrap.sh`, Multipass `cloud-init.yaml`).
  - `dokploy/`: test instance on a Dokploy server. `docker-compose.yml`
    (derived from the osmanage template, TLS by Dokploy's Traefik, secrets as
    Dokploy file mounts) and `bauen.sh` (builds the eight own images, Go
    services with `prod-gowork`, and pushes them to `$OS_REGISTRY`). Docs:
    `docs/06-dokploy.md`.

## Branch model

- `upstream`: pure upstream snapshots only. Each commit has the trailer
  `Upstream-Snapshot: <version>`. Never commit to it by hand.
- `main`: upstream merged in, plus our changes. Feature branches go to `main`
  through pull requests.

## Rules for changes

- Keep diffs to upstream files small and local. Prefer new files. Mark changed
  upstream code with a `GRUENE:` comment so merge conflicts are easy to resolve.
- Do not reformat or rename upstream code.
- Root `.gitignore`: its OS3 patterns are anchored to `/`, because otherwise
  they would hide vendored sources such as `openslides-client/client`.
- Root `make run-tests` relies on git submodules and does nothing here. Run
  backend tests with `gruene/scripts/backend-tests.sh` (upstream
  `make run-tests` in `openslides-backend` clashes with the running instance's
  ports), client tests with `cd openslides-client && make run-tests`.
- Data model: our fields and collections are prefixed `gruene_`. Our
  migrations use the reserved range `mig_0900_gruene_*` to `mig_0999_gruene_*`.
  Migrations are tracked per index, so later upstream numbers still run, but
  only `instanz.sh aktualisieren` applies them. Workflow and reasons:
  `gruene/docs/03-weiterentwickeln.md`.
- Describe every new feature or fix for users, in German, in
  `gruene/docs/05-eigene-funktionen.md`.
- Client texts stay English in code. German translations of our texts go to
  `openslides-client/client/src/assets/i18n/gruene/de.po`, which is loaded on
  top of `de.po`. Do not edit `de.po`.
- If you change `lib/openslides-go`, `instanz.sh` rebuilds all Go services
  against it (`prod-gowork` target).
