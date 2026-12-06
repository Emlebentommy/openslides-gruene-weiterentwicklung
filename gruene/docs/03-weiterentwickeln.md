# 3. Weiterentwickeln

Der Quellcode aller OpenSlides-Dienste liegt direkt in diesem Repo. Eine
Weiterentwicklung bedeutet: Dateien ändern, ausprobieren, committen.

Es gibt zwei Arten, Änderungen auszuprobieren:

| | Entwicklungsmodus (`make dev`) | Eigene Version (`instanz.sh start`) |
|---|---|---|
| Wofür | Beim Programmieren | Vor dem Übernehmen nach `main` und im Betrieb |
| Änderungen sichtbar | Sofort (Client baut automatisch neu, Backend lädt neu) | Nach neuem Bau (Client: ca. 10 Minuten) |
| Daten | Eigene Test-Datenbank | Die echte Instanz-Datenbank |
| Anmeldung | `admin` / `admin` | `superadmin` / Passwort der Instanz |
| Bauweise | Entwicklungs-Images aller Dienste | Produktions-Images, nur für geänderte Dienste |

Beide nutzen Port 8000. Es kann also immer nur eins von beiden laufen.

## Arbeitsablauf mit Git

```bash
cd ~/openslides-gruene-weiterentwicklung
git checkout main
git pull

# 1. Eigenen Branch für die Weiterentwicklung anlegen
git checkout -b feature/kurze-beschreibung

# 2. Ändern und im Entwicklungsmodus ausprobieren (siehe unten)

# 3. Als eigene Version bauen und testen
gruene/scripts/instanz.sh start

# 4. Committen und hochladen
git add -A
git commit -m "Kurze Beschreibung der Änderung"
git push -u origin feature/kurze-beschreibung
```

Dann auf GitHub einen **Pull Request** von `feature/kurze-beschreibung` nach
`main` öffnen. Nach dem Zusammenführen auf der VM:

```bash
git checkout main
git pull
gruene/scripts/instanz.sh aktualisieren
```

### Regeln, die spätere Updates leicht machen

Jede Änderung an OpenSlides-Dateien kann beim nächsten offiziellen Update
einen Merge-Konflikt verursachen (siehe [4. Neue OpenSlides-Version
übernehmen](04-upstream-aktualisieren.md)). Deshalb:

- **Nie auf dem Branch `upstream` arbeiten.** Er enthält nur offizielle Stände.
- **Lieber neue Dateien als große Umbauten** bestehender Dateien. Eine neue
  Angular-Komponente oder eine neue Backend-Aktion verursacht keine Konflikte.
  Eine umgeschriebene bestehende Datei verursacht sie fast sicher.
- **Geänderte Stellen markieren**, z. B. mit einem Kommentar `GRUENE:`. So
  findest du sie bei Konflikten schnell wieder: `git grep -n "GRUENE:"`.
- **Eine Weiterentwicklung pro Branch und Pull Request.** Kleine, klar
  benannte Änderungen lassen sich später leichter prüfen und anpassen.
- **Nichts ändern, nur weil es geht.** Formatierungen oder Umbenennungen in
  OpenSlides-Dateien erzeugen Konflikte ohne Nutzen.

## Entwicklungsmodus (`make dev`)

Das ist die offizielle Entwicklungsumgebung von OpenSlides. Sie baut
Entwicklungs-Images **aller** Dienste aus diesem Repo und bindet den
Quellcode direkt ein.

```bash
gruene/scripts/instanz.sh stopp     # die Instanz belegt sonst Port 8000
make dev                            # beim ersten Mal 10–20 Minuten
```

Danach im Browser: `https://<IP-der-VM>:8000`, Anmeldung mit `admin` /
`admin`. `make dev` läuft im Vordergrund und zeigt die Protokolle. Mit
Strg+C beenden, dann aufräumen:

```bash
make dev-stop                       # Entwicklungsumgebung stoppen
gruene/scripts/instanz.sh start     # Instanz wieder starten
```

Nützliche Varianten (alle: `make dev-help`):

| Befehl | Wirkung |
|---|---|
| `make dev-detached` | Im Hintergrund starten |
| `make dev-log backend` | Protokolle eines Dienstes ansehen |
| `make dev-restart backend` | Einen Dienst neu starten |
| `make dev-enter backend` | Shell im Container öffnen (z. B. für Tests) |
| `make dev-clean` | Stoppen und Test-Datenbank löschen |

Änderungen an `openslides-client/client/src` und an
`openslides-backend/openslides_backend` werden sofort übernommen. Bei
Änderungen an Abhängigkeiten (`package.json`, `requirements*.txt`) oder
Dockerfiles: `make dev-stop` und neu `make dev`.

> Ressourcen: Der Entwicklungsmodus braucht deutlich mehr Arbeitsspeicher als
> die Instanz. Mit 8 GB RAM wird es knapp, 12–16 GB sind angenehm.

## Eigene Version bauen (`instanz.sh start`)

`gruene/scripts/instanz.sh start` vergleicht jedes Dienst-Verzeichnis mit dem
letzten offiziellen OpenSlides-Stand (Branch `upstream`). Das zählt auch
nicht committete Änderungen und neue Dateien.

- **Unveränderte Dienste** laufen mit den offiziellen Images
  (`ghcr.io/openslides/openslides/…:4.3.9`).
- **Geänderte Dienste** werden aus dem Quellcode gebaut und heißen
  `gruene/openslides-…:4.3.9-gruene`. Im Client steht dann als Version
  „4.3.9-gruene“ (im Impressum und unter `https://…:8000/assets/version.txt`).

Was gerade gilt, zeigt:

```bash
gruene/scripts/instanz.sh status
```

Bei Bedarf lässt sich die Auswahl erzwingen:

```bash
OPENSLIDES_EIGENE_DIENSTE="client backend" gruene/scripts/instanz.sh start   # genau diese
OPENSLIDES_EIGENE_DIENSTE=alle  gruene/scripts/instanz.sh start              # alles selbst bauen
OPENSLIDES_EIGENE_DIENSTE=keine gruene/scripts/instanz.sh start              # nur offizielle Images
```

Kurznamen: `proxy client backend auth autoupdate icc media projector search vote`.

## Wo finde ich was?

| Ich möchte … | Ort |
|---|---|
| Texte, Masken, Abläufe in der Oberfläche ändern | `openslides-client/client/src/app/site/pages/…` (z. B. `meetings/pages/motions` für Anträge) |
| Deutsche Übersetzungen anpassen | `openslides-client/client/src/assets/i18n/de.po` |
| Wiederverwendbare Oberflächen-Bausteine | `openslides-client/client/src/app/ui/` |
| Eine Aktion auf dem Server ändern (Prüfungen, Abläufe, Berechtigungen) | `openslides-backend/openslides_backend/action/actions/<sammlung>/` (z. B. `motion/`) |
| Neue Felder oder Sammlungen im Datenmodell | `*/meta/collections/<sammlung>.yml`, siehe unten |
| Abstimmungen | `openslides-vote-service/` (Server) und `…/meetings/pages/polls` (Client) |
| Beamer-Ansicht | `openslides-projector-service/` |

Die Dienste haben eigene Anleitungen, z. B.
`openslides-client/DEVELOPMENT.md`, `openslides-backend/README.md` und
`openslides-backend/docs/`.

## Änderungen am Datenmodell

Neue Felder sind die aufwendigste Art von Weiterentwicklung, weil fast alle
Dienste das Datenmodell kennen. Wenn möglich zuerst ohne neue Felder
auskommen. Falls doch nötig:

1. Das Modell in **`openslides-backend/meta/collections/<sammlung>.yml`**
   ändern. Das Format beschreibt `openslides-backend/meta/README.md`.
2. Die anderen Kopien angleichen:

   ```bash
   gruene/scripts/meta-abgleichen.sh
   ```

   (Kopien liegen in `openslides-client/meta`, `openslides-search-service/meta`
   und `lib/openslides-go/meta`. `instanz.sh` warnt, wenn sie
   auseinanderlaufen.)
3. Den generierten Go-Code der gemeinsamen Bibliothek neu erzeugen:

   ```bash
   docker run --rm -u "$(id -u):$(id -g)" -e GOCACHE=/tmp/go -e GOPATH=/tmp/go \
     -v "$PWD/lib/openslides-go:/src" -w /src golang:1.26-alpine go generate ./...
   ```

4. Im Backend die Datenbank-Migration ergänzen
   (`openslides-backend/openslides_backend/migrations/`, Ablauf in
   `openslides-backend/docs/migration_route.md`).
5. Das Feld im Client und in den Aktionen des Backends verwenden.

Weil sich dabei `lib/openslides-go` ändert, baut `instanz.sh` automatisch
**alle Go-Dienste** (autoupdate, icc, projector, search, vote) mit dieser
lokalen Bibliothek. Das entspricht dem offiziellen `build.sh --local-go`.
Der Entwicklungsmodus (`make dev`) nutzt die lokale Bibliothek ohnehin.

## Tests

Die offiziellen Tests laufen pro Dienst im jeweiligen Verzeichnis, z. B.:

```bash
cd openslides-backend && make run-tests
cd openslides-client  && make run-tests
```

Das zentrale `make run-tests` im Wurzelverzeichnis funktioniert hier nicht,
weil es Git-Submodule erwartet. In diesem Repo sind die Dienste normale
Verzeichnisse.

## Mit Claude Code weiterentwickeln

Die Datei [`CLAUDE.md`](../../CLAUDE.md) im Wurzelverzeichnis beschreibt den
Aufbau dieses Repos für Claude Code. Eine Weiterentwicklung lässt sich dann
z. B. so beschreiben: „Füge bei Anträgen im Client eine Schaltfläche hinzu,
die …“. Claude arbeitet auf einem eigenen Branch, und du testest das
Ergebnis auf der VM mit `instanz.sh start`.
