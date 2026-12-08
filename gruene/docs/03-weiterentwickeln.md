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
| Deutsche Texte eigener Funktionen, Übersetzungen korrigieren | `openslides-client/client/src/assets/i18n/gruene/de.po`, siehe unten |
| Wiederverwendbare Oberflächen-Bausteine | `openslides-client/client/src/app/ui/` |
| Eine Aktion auf dem Server ändern (Prüfungen, Abläufe, Berechtigungen) | `openslides-backend/openslides_backend/action/actions/<sammlung>/` (z. B. `motion/`) |
| Neue Felder oder Sammlungen im Datenmodell | `*/meta/collections/<sammlung>.yml`, siehe unten |
| Abstimmungen | `openslides-vote-service/` (Server) und `…/meetings/pages/polls` (Client) |
| Beamer-Ansicht | `openslides-projector-service/` |

Die Dienste haben eigene Anleitungen, z. B.
`openslides-client/DEVELOPMENT.md`, `openslides-backend/README.md` und
`openslides-backend/docs/`.

## Texte und Übersetzungen

Im Code stehen Texte auf Englisch, z. B.
`{{ 'Individual speaking time' | translate }}`. Die deutschen Fassungen
eigener Texte stehen in
**`openslides-client/client/src/assets/i18n/gruene/de.po`**:

```po
msgid "Individual speaking time"
msgstr "Individuelle Redezeit"
```

Der Client lädt diese Datei zusätzlich zur offiziellen `de.po`. Bei gleichem
englischem Text gilt unsere Fassung. So lassen sich auch Übersetzungen von
OpenSlides korrigieren, ohne `de.po` zu ändern. Die offizielle `de.po` selbst
bitte nicht bearbeiten: OpenSlides ändert sie bei fast jedem Update, eigene
Änderungen darin führen zu Merge-Konflikten.

## Änderungen am Datenmodell

Neue Felder sind die aufwendigste Art von Weiterentwicklung, weil fast alle
Dienste das Datenmodell kennen. Wenn möglich zuerst ohne neue Felder
auskommen. Falls doch nötig, gelten zwei Regeln:

- **Eigene Felder und Sammlungen heißen `gruene_…`**, z. B.
  `speaker.gruene_speaking_time`. So kollidieren sie nie mit Feldern, die
  OpenSlides später selbst einführt.
- **Eigene Migrationen haben die Nummern 0900 bis 0999**
  (`mig_0900_gruene_…`, `mig_0901_gruene_…`). OpenSlides selbst ist bei etwa
  0100. Die Datenbank vermerkt jede Migration einzeln, und das Backend führt
  jede aus, die dort nicht als erledigt vermerkt ist. Eine spätere
  OpenSlides-Migration 0104 läuft deshalb auch dann noch, wenn unsere 0900
  schon gelaufen ist. Dafür sorgen zwei Stellen mit `GRUENE:`, denn
  OpenSlides selbst rechnet mit lückenlosen Nummern (siehe [5. Eigene
  Funktionen und
  Korrekturen](05-eigene-funktionen.md#datenbank-migrationen-neuer-openslides-versionen)).
  Hätten wir selbst die 0104 belegt, hielte die Datenbank die gleichnamige
  OpenSlides-Migration später für erledigt.

Ablauf:

1. Instanz sichern: `gruene/scripts/instanz.sh sicherung`
2. **Bevor** du das Modell änderst, den bisherigen Stand als Vergleichsbasis
   ablegen:

   ```bash
   gruene/scripts/datenmodell.sh vorbereiten
   ```

3. Das Modell in **`openslides-backend/meta/collections/<sammlung>.yml`**
   ändern (Format: `openslides-backend/meta/README.md`) und mit
   `# GRUENE: …` kommentieren. Nur diese Kopie ändern, die anderen gleicht
   das Skript in Schritt 5 an.
4. Den Migrationsordner mit der nächsten freien Nummer anlegen, z. B.
   `openslides-backend/openslides_backend/migrations/migrations/mig_0901_gruene_<beschreibung>/`,
   darin eine `migration.py`. Vorlage ist
   `mig_0900_gruene_speaker_speaking_time/migration.py`. Für ein neues Feld
   genügt es, die Beschreibung und `ORIGIN_COLLECTIONS` anzupassen.
5. Alles Abgeleitete erzeugen:

   ```bash
   gruene/scripts/datenmodell.sh erzeugen
   ```

   Das Skript erzeugt das SQL der Migration (`schema_diff.sql`), das
   Datenbankschema (`meta/dev/sql/schema_relational.sql`) und die
   Python-Modelle des Backends. Es gleicht die meta-Kopien in Client, Suche
   und Go-Bibliothek an und erzeugt den Go-Code in `lib/openslides-go`. Die
   erzeugte `schema_diff.sql` danach kurz ansehen.

   Dabei prüft `gruene/scripts/views-pruefen.py`, ob die Migration jede
   Datenbank-View neu anlegt, die sich geändert hat. Der Generator von
   OpenSlides vergisst bei einer neuen n:m-Beziehung zwischen zwei
   bestehenden Sammlungen die View einer Seite (so geschehen bei
   `meeting_user.gruene_sherpa_group_ids`). Fehlt eine View, stürzt nach der
   Migration der Autoupdate-Dienst ab („column … does not exist“). Das
   Skript ergänzt fehlende Views am Ende von `schema_diff.sql` und meldet
   das. Die Backend-Tests merken davon nichts, weil sie die Datenbank direkt
   aus `schema_relational.sql` anlegen.
6. Das Feld verwenden: in den Aktionen des Backends und im Client-Modell
   (`openslides-client/client/src/app/domain/models/…`). Damit der Client
   das Feld lädt, gehört es dort in `REQUESTABLE_FIELDS`. Neue Sammlungen
   brauchen außerdem Leserechte im Autoupdate-Dienst
   (`openslides-autoupdate-service/internal/restrict/collection/`).
   Felder mit Standardwert gehören außerdem in die Startdaten
   `openslides-backend/data/initial-data.json` (neue Instanzen) und
   `data/example-data.json` (Entwicklungsmodus). Sonst bricht der erste Start
   einer neuen Instanz in `organization.initial_import` ab. Den
   `_migration_index` am Anfang beider Dateien hat `datenmodell.sh erzeugen`
   in Schritt 5 schon auf die Nummer der neuen Migration gesetzt, wie es der
   Backend-Test `test_play_with_migrations` verlangt. Zeitstempel
   (`timestamp`) brauchen in Aktionen ein `datetime`, keine Zahl.
7. Testen (siehe unten), dann `gruene/scripts/instanz.sh aktualisieren`. Das
   baut die geänderten Dienste und führt die neue Migration aus.

Weil sich dabei `lib/openslides-go` ändert, baut `instanz.sh` automatisch
**alle Go-Dienste** (autoupdate, icc, projector, search, vote) mit dieser
lokalen Bibliothek. Das entspricht dem offiziellen `build.sh --local-go`.
Der Entwicklungsmodus (`make dev`) nutzt die lokale Bibliothek ohnehin.

## Tests

Die Backend-Tests laufen mit:

```bash
gruene/scripts/backend-tests.sh                                  # alle Tests (dauert lange)
gruene/scripts/backend-tests.sh tests/system/action/speaker      # ein Verzeichnis
gruene/scripts/backend-tests.sh -k speaking_time tests/system/action/speaker
```

Alle Angaben gehen an `pytest`. Das Skript baut Backend und Auth-Dienst aus
diesem Repo in einer eigenen Testumgebung (`gruene/testumgebung/backend.yml`)
und belegt keine Ports. Es läuft also auch, während die Instanz läuft. Das
offizielle `make run-tests` in `openslides-backend` holt dagegen den
Auth-Dienst von GitHub und belegt Ports, die die Instanz schon nutzt.

Die Client-Tests laufen im Verzeichnis des Clients:

```bash
cd openslides-client && make run-tests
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
