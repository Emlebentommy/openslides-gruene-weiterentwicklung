# OpenSlides – Grüne Weiterentwicklung

Dieses Repo enthält **OpenSlides 4** vollständig im Quellcode (aktuell Version
**4.3.9**, siehe [`VERSION`](../VERSION)). Dazu kommen Werkzeuge, um OpenSlides
auf einer virtuellen Maschine (VM) auf dem eigenen PC zu betreiben und
eigene Weiterentwicklungen einzubauen.

> Das offizielle OpenSlides-README findest du unter [`README.md`](../README.md).
> OpenSlides ist freie Software unter der MIT-Lizenz ([`LICENSE`](../LICENSE),
> [`AUTHORS`](../AUTHORS)).

## Schnellstart

1. **VM anlegen**, z. B. mit [Multipass](https://canonical.com/multipass):

   ```bash
   curl -fsSL -o cloud-init.yaml https://raw.githubusercontent.com/Emlebentommy/openslides-gruene-weiterentwicklung/main/gruene/vm/cloud-init.yaml
   multipass launch 24.04 --name openslides --cpus 4 --memory 8G --disk 60G --timeout 1800 --cloud-init cloud-init.yaml
   ```

   Unter Windows (PowerShell) `curl.exe` statt `curl` schreiben.

2. **OpenSlides starten** (in der VM):

   ```bash
   multipass shell openslides
   cd ~/openslides-gruene-weiterentwicklung
   gruene/scripts/instanz.sh start
   ```

3. **Im Browser öffnen:** `https://<IP-der-VM>:8000`. Die IP zeigt
   `multipass info openslides`. Melde dich als `superadmin` an. Das Passwort
   zeigt `gruene/scripts/instanz.sh passwort`.

Ausführlich, auch für VirtualBox/Hyper-V ohne Multipass:
[VM einrichten](../gruene/docs/01-vm-einrichten.md).

## Anleitungen

| | |
|---|---|
| [1. VM einrichten](../gruene/docs/01-vm-einrichten.md) | VM anlegen (Multipass oder VirtualBox/Hyper-V), Zugang per SSH und VS Code |
| [2. OpenSlides betreiben](../gruene/docs/02-openslides-betreiben.md) | Starten, Stoppen, Passwort, Einstellungen, Sicherungen |
| [3. Weiterentwickeln](../gruene/docs/03-weiterentwickeln.md) | Arbeitsablauf, Entwicklungsmodus, eigene Version bauen und testen |
| [4. Neue OpenSlides-Version übernehmen](../gruene/docs/04-upstream-aktualisieren.md) | Offizielle Updates einspielen, ohne eigene Änderungen zu verlieren |
| [5. Eigene Funktionen und Korrekturen](../gruene/docs/05-eigene-funktionen.md) | Was diese Version zusätzlich kann und welche OpenSlides-Fehler behoben sind |
| [6. Testinstanz auf Dokploy](../gruene/docs/06-dokploy.md) | OpenSlides auf einem Server mit Dokploy betreiben, Images bauen und einspielen |

## Aufbau des Repos

| Verzeichnis | Inhalt |
|---|---|
| `openslides-client/` | Weboberfläche (Angular/TypeScript) |
| `openslides-backend/` | Aktionen, Berechtigungen, Datenbanklogik (Python) |
| `openslides-*-service/` | Weitere Dienste: Anmeldung (`auth`), Live-Aktualisierung (`autoupdate`), Abstimmungen (`vote`), Dateien (`media`), Beamer (`projector`), Suche (`search`), Benachrichtigungen (`icc`) |
| `openslides-proxy/` | Einstiegspunkt (Traefik), verteilt Anfragen auf die Dienste |
| `*/meta/` | Datenmodell (`models.yml`), in mehreren Diensten als Kopie |
| `lib/openslides-go/` | Gemeinsame Go-Bibliothek der Go-Dienste |
| `openslides-cli/` | Verwaltungswerkzeug `osmanage` und Vorlage für die `docker-compose.yml` |
| `dev/`, `Makefile` | Offizielle Entwicklungsumgebung (`make dev`) |
| **`gruene/`** | **Unsere Werkzeuge und Anleitungen** |

Bei OpenSlides selbst liegt jeder Dienst in einem eigenen Git-Repo
(Submodule). Hier sind alle Dienste in **einem** Repo zusammengeführt. So
kann eine Weiterentwicklung, die z. B. Client und Backend betrifft, in einem
einzigen Pull Request landen.

## Branches

| Branch | Zweck |
|---|---|
| `upstream` | Nur unveränderte offizielle OpenSlides-Releases, ein Commit pro Version. Wird ausschließlich mit `gruene/scripts/upstream-sync.sh` befüllt. |
| `main` | OpenSlides plus unsere Weiterentwicklungen. Läuft auf der VM. |
| `feature/…` | Einzelne Weiterentwicklungen, werden per Pull Request nach `main` übernommen. |
