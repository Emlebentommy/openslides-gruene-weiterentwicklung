# 2. OpenSlides betreiben

Alles läuft über ein Skript im Repo. Die Befehle werden **in der VM** im
Repo-Verzeichnis ausgeführt:

```bash
cd ~/openslides-gruene-weiterentwicklung
gruene/scripts/instanz.sh <befehl>
```

## Die wichtigsten Befehle

| Befehl | Wirkung |
|---|---|
| `start` | Konfiguration erzeugen, geänderte Dienste bauen, alles starten |
| `stopp` | Alle Container stoppen. Die Daten bleiben erhalten. |
| `neustart` | `stopp` und danach `start` |
| `status` | Version, Herkunft jedes Dienstes (offiziell oder selbst gebaut), Zustand der Container |
| `logs [dienst]` | Protokolle live verfolgen (Strg+C beendet), z. B. `logs backendAction` |
| `passwort` | Passwort des Benutzers `superadmin` anzeigen |
| `aktualisieren` | Nach `git pull` oder einem OpenSlides-Update: neu bauen, starten, Datenbank migrieren, nach einer Migration die Go-Dienste neu starten |
| `sicherung` | Datenbank sichern |
| `wiederherstellen <datei>` | Sicherung zurückspielen |
| `zuruecksetzen` | **Alle** Daten löschen (fragt vorher nach) |
| `konfig` | Nur die `docker-compose.yml` neu erzeugen, nichts starten |
| `testpostfach an`, `testpostfach aus` | [Test-Postfach](#test-postfach-für-e-mails) ein- oder ausschalten. Ohne Zusatz zeigt `testpostfach` die Adresse an. |
| `osmanage …` | Das offizielle Verwaltungswerkzeug aufrufen, z. B. `osmanage --help` |

## Erster Start

```bash
gruene/scripts/instanz.sh start
```

Beim ersten Mal passiert Folgendes:

1. Das Verwaltungswerkzeug `osmanage` wird aus dem Quellcode in
   `openslides-cli/` gebaut.
2. In `~/openslides-instanz/` entstehen zufällige Passwörter und Schlüssel
   (`secrets/`), ein selbst signiertes Zertifikat und die
   `docker-compose.yml`.
3. Die offiziellen OpenSlides-Images werden geladen (etwa 2–3 GB).
4. Alle Container starten. Das Skript wartet, bis OpenSlides antwortet, und
   zeigt dann die Adresse an.

Das dauert beim ersten Mal 5–15 Minuten, danach nur noch Sekunden.

## Im Browser öffnen

| VM-Art | Adresse |
|---|---|
| Multipass, Hyper-V | `https://<IP-der-VM>:8000` (IP: `multipass info openslides` bzw. `ip -4 addr`) |
| VirtualBox mit Port-Weiterleitung | `https://localhost:8000` |

Der Browser warnt vor dem Zertifikat, weil es selbst signiert ist. Das ist
auf der VM in Ordnung: „Erweitert“ → „Weiter zu … (unsicher)“.

Anmelden mit Benutzername **`superadmin`** und dem Passwort aus
`gruene/scripts/instanz.sh passwort`. Nach der Anmeldung siehst du die
Organisationsverwaltung und kannst Sitzungen anlegen.

## Wo liegt was?

| Ort | Inhalt |
|---|---|
| `~/openslides-gruene-weiterentwicklung/` | Das Repo: Quellcode und Skripte |
| `~/openslides-instanz/secrets/` | Passwörter, Schlüssel, Zertifikat. **Nie einchecken oder weitergeben.** |
| `~/openslides-instanz/docker-compose.yml` | Erzeugt, nicht von Hand ändern (wird bei jedem `start` neu geschrieben) |
| `~/openslides-instanz/lokal.yml` | Deine eigenen Einstellungen (optional, siehe unten) |
| `~/openslides-instanz/sicherungen/` | Sicherungen |
| `~/openslides-instanz/testpostfach-an` | Schalter: Gibt es die Datei, ist das Test-Postfach eingeschaltet |
| Docker-Volume `openslides-instanz_postgres-data` | Die Datenbank, inklusive hochgeladener Dateien |

## Eigene Einstellungen (`lokal.yml`)

Einstellungen, die nur diese VM betreffen, kommen in
`~/openslides-instanz/lokal.yml`. Die Datei wird zuletzt eingelesen und
überschreibt die Grundkonfiguration aus `gruene/instanz/config.yml`. Danach
`gruene/scripts/instanz.sh start` ausführen.

Beispiel: anderer Port und E-Mail-Versand (für Einladungen und
Passwort-Zurücksetzen):

```yaml
port: 8443

services:
  backendAction:
    environment:
      EMAIL_HOST: smtp.example.org
      EMAIL_PORT: 465
      EMAIL_HOST_USER: openslides@example.org
      EMAIL_HOST_PASSWORD: geheim
      EMAIL_CONNECTION_SECURITY: "SSL/TLS"   # oder "STARTTLS" / "NONE"
      DEFAULT_FROM_EMAIL: openslides@example.org
```

Alle Möglichkeiten: `openslides-cli/contrib/example-config.yml` und
[INSTALL.md](../../INSTALL.md) von OpenSlides.

## Test-Postfach für E-Mails

Zum Ausprobieren von E-Mails (Zugangsdaten, [Benachrichtigung über neue
Anträge](05-eigene-funktionen.md#e-mails-über-neue-anträge))
gibt es ein Test-Postfach ([Mailpit](https://mailpit.axllent.org/)). Es fängt
**alle** E-Mails von OpenSlides ab. Nichts geht an die echten Adressen, auch
wenn in `lokal.yml` ein E-Mail-Server eingetragen ist.

```bash
gruene/scripts/instanz.sh testpostfach an
```

Danach zeigt das Skript die Adresse der Weboberfläche an, auf der VM mit
Multipass `https://<IP-der-VM>:8025`. Sie nutzt dasselbe selbst signierte
Zertifikat wie OpenSlides, die Browser-Warnung also einmal bestätigen.
Anmelden mit Benutzername **`testpostfach`** und dem Passwort aus
`gruene/scripts/instanz.sh testpostfach passwort`. Bei VirtualBox braucht
Port 8025 eine eigene Port-Weiterleitung wie Port 8000.

- Die E-Mails liegen nur im Container. Sie sind weg, sobald das
  Test-Postfach neu startet, z. B. bei `stopp`, `neustart`,
  `testpostfach aus` oder einem Neustart der VM.
- Ausschalten: `gruene/scripts/instanz.sh testpostfach aus`. Danach gilt
  wieder der E-Mail-Server aus `lokal.yml`, falls einer eingetragen ist.
- Technik: `gruene/instanz/testpostfach.yml` kommt zur erzeugten
  `docker-compose.yml` dazu und leitet den Versand des Backends auf das
  Test-Postfach um. Passwort und Prüfsumme liegen in
  `~/openslides-instanz/secrets/`.

## Sicherungen

```bash
gruene/scripts/instanz.sh sicherung
```

Das legt `~/openslides-instanz/sicherungen/openslides-<datum>.tar.gz` an. Die
Datei enthält:

- `datenbank.sql`: die komplette Datenbank, bei OpenSlides 4 auch alle
  hochgeladenen Dateien
- `secrets/`: Passwörter und Schlüssel der Instanz
- `info.txt`: OpenSlides-Version und Repo-Stand

**Sicherungen auch außerhalb der VM aufbewahren**, z. B. mit Multipass:

```bash
multipass transfer openslides:/home/ubuntu/openslides-instanz/sicherungen/openslides-2026-01-31_18-00-00.tar.gz .
```

Zurückspielen (ersetzt die aktuelle Datenbank, fragt vorher nach). Die
Datenbank wird dabei komplett neu angelegt, das klappt also auch nach einem
misslungenen Update, dessen Migration schon neue Tabellen angelegt hat:

```bash
gruene/scripts/instanz.sh wiederherstellen ~/openslides-instanz/sicherungen/openslides-2026-01-31_18-00-00.tar.gz
```

Vor jedem Update und vor dem Ausprobieren größerer eigener Änderungen lohnt
sich eine Sicherung.

## Nach einem Neustart von PC oder VM

Läuft die VM wieder (`multipass start openslides`), startet OpenSlides von
selbst. Ausnahme: Wurde es vorher mit `instanz.sh stopp` beendet, bleibt es
aus, bis du `instanz.sh start` aufrufst.

## Probleme lösen

| Problem | Lösung |
|---|---|
| Seite lädt nicht | `gruene/scripts/instanz.sh status`: Laufen alle Container? Danach `logs` ansehen. |
| `permission denied … docker.sock` | Nach der Einrichtung einmal ab- und wieder anmelden. |
| `port is already allocated` | Läuft noch der Entwicklungsmodus (`make dev`)? Erst `make dev-stop`, dann `instanz.sh start`. |
| Bau des Clients bricht ab (`Killed`, `JavaScript heap out of memory`) | Zu wenig Arbeitsspeicher. VM mit mehr RAM betreiben (`multipass set local.openslides.memory=12G` bei gestoppter VM). |
| E-Mails kommen nicht an | `gruene/scripts/instanz.sh logs backendAction` zeigt Fehler beim Versand. Zum Testen das [Test-Postfach](#test-postfach-für-e-mails) einschalten. |
| Festplatte voll | `docker system df` zeigt den Verbrauch. `docker image prune` entfernt alte Images. |
| Passwort von `superadmin` vergessen | `gruene/scripts/instanz.sh passwort` zeigt das ursprüngliche Passwort. Wurde es in OpenSlides geändert, setzt `gruene/scripts/instanz.sh osmanage set-password --user_id 1 --password 'NeuesPasswort'` ein neues. |
| Alles kaputtgespielt | `instanz.sh zuruecksetzen` und dann `instanz.sh start` legt eine frische, leere Instanz an. |
