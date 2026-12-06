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
  - `vm/`: VM bootstrap (`vm-bootstrap.sh`, Multipass `cloud-init.yaml`).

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
  tests per service instead, e.g. `cd openslides-backend && make run-tests`.
- If you change `lib/openslides-go`, `instanz.sh` rebuilds all Go services
  against it (`prod-gowork` target).
