# 6. Testinstanz auf Dokploy

Neben der VM auf dem eigenen PC kann OpenSlides als Testinstanz auf einem
Server mit [Dokploy](https://dokploy.com) laufen. Gedacht ist das für wenige
gleichzeitige Nutzer, nicht für Veranstaltungen.

Alle Dateien dazu liegen in `gruene/dokploy/`:

| Datei | Inhalt |
|---|---|
| `docker-compose.yml` | Compose-Datei für Dokploy (abgeleitet aus der offiziellen Vorlage) |
| `bauen.sh` | Baut die Images der geänderten Dienste und lädt sie in eine Registry |

## Wie es aufgebaut ist

- **Gebaut wird nicht auf dem Server.** Fast alle Dienste sind gegenüber
  OpenSlides verändert. Allein der Client braucht beim Bauen mehrere GB
  Arbeitsspeicher. Deshalb baut `bauen.sh` die Images z. B. in der VM und
  lädt sie in eine private Registry. Dokploy lädt sie nur herunter.
- **Selbst gebaut:** proxy, client, backend, autoupdate, icc, projector,
  search, vote (Tag `<VERSION>-gruene`). **Offiziell** von ghcr.io: auth,
  media (Tag `<VERSION>`).
- **HTTPS** macht das Traefik von Dokploy (Let's Encrypt). Der
  OpenSlides-Proxy spricht intern nur HTTP auf Port 8000 und hängt dafür im
  Netz `dokploy-network`. Ports auf dem Server werden keine geöffnet.
- **Geheimnisse** (Passwörter, Schlüssel) liegen als Datei-Mounts in Dokploy,
  nicht im Repo.

## Einrichten

1. **Registry:** In Dokploy einen Compose-Dienst mit dem Image `registry:3`
   anlegen, mit Benutzer/Passwort (`REGISTRY_AUTH=htpasswd`) und eigener
   Domain. Unter *Settings → Registry* in Dokploy mit denselben Zugangsdaten
   eintragen, damit der Server die Images laden darf.
2. **Images bauen und hochladen** (in der VM):

   ```bash
   docker login <registry>
   OS_REGISTRY=<registry>/openslides gruene/dokploy/bauen.sh
   ```

3. **Compose-Dienst anlegen:** Inhalt von `gruene/dokploy/docker-compose.yml`
   als „Raw“ einfügen oder das Repo als Quelle mit diesem Pfad wählen.
4. **Environment** setzen:

   ```
   OS_REGISTRY=<registry>/openslides
   OS_TAG=4.3.9-gruene-<Commit>   (Ausgabe von bauen.sh)
   OS_UPSTREAM_TAG=4.3.9
   GRUENE_SHERPA=testdaten
   ```

5. **Geheimnisse** unter *Advanced → Mounts* als Datei-Mounts anlegen, jeweils
   mit dem Pfad `secrets/<name>`:

   | Name | Inhalt |
   |---|---|
   | `auth_token_key`, `auth_cookie_key`, `internal_auth_password` | 32 Zufallsbytes, Base64 (`openssl rand -base64 32`) |
   | `postgres_password` | Zufälliges Passwort, z. B. 40 Zeichen |
   | `superadmin` | Passwort des Benutzers `superadmin` |

   Ohne Zeilenumbruch am Ende eintragen.
6. **Domain** auf den Dienst `proxy`, Port `8000`, HTTPS mit Let's Encrypt.
7. **Deploy.** Beim ersten Start legt das Backend Datenbank, Organisation
   und den Benutzer `superadmin` an. Das dauert ein bis zwei Minuten.

## Anmelden

Benutzername `superadmin`, Passwort aus dem Datei-Mount `secrets/superadmin`
(Dokploy → Dienst → *Advanced → Mounts*).

## Neue Version einspielen

1. **Images bauen** (in der VM): `git pull`, dann `bauen.sh`. Die Images
   bekommen den Tag `<VERSION>-gruene-<Commit>`, z. B. `4.3.9-gruene-1f822bd`.
2. **Datenbank sichern:** In Dokploy unter *Schedules* den Eintrag
   „OpenSlides: Datenbank sichern“ mit *Run* starten (siehe unten).
3. **Deployen:** In Dokploy `OS_TAG` auf den neuen Tag setzen (bei einem
   Upstream-Update auch `OS_UPSTREAM_TAG`) und *Deploy* drücken.
4. **Datenbank migrieren:** Schedule „OpenSlides: Datenbank migrieren“
   starten. Das Log zeigt am Ende `current_migration_index` und
   `target_migration_index`; beide müssen gleich sein.
5. **Go-Dienste neu starten,** wenn sich der Migrationsstand geändert hat:
   autoupdate, icc, projector, search und vote (Dokploy → Dienst →
   *Logs/Containers* → Restart). Sie lesen neue Datentypen der Datenbank nur
   beim Start (siehe `instanz.sh aktualisieren`).

### Schedules für Wartung

Befehle im Container laufen am einfachsten über *Schedules* des
Compose-Dienstes (Zeitplan aus, nur manuell mit *Run*):

| Name | Dienst | Befehl |
|---|---|---|
| OpenSlides: Migrationsstand anzeigen | `backendManage` | `export PGPASSWORD="$(cat "$DATABASE_PASSWORD_FILE")" && python openslides_backend/migrations/migrate.py stats` |
| OpenSlides: Datenbank migrieren | `backendManage` | `export PGPASSWORD="$(cat "$DATABASE_PASSWORD_FILE")" && python openslides_backend/migrations/migrate.py migrate && python openslides_backend/migrations/migrate.py stats` |
| OpenSlides: Datenbank sichern | `postgres` | `mkdir -p /var/lib/postgresql/data/sicherungen && pg_dump -U openslides -d openslides -Fc -f /var/lib/postgresql/data/sicherungen/openslides-$(date +%Y%m%d-%H%M).dump` |

`PGPASSWORD` muss gesetzt werden: Beim normalen Start setzt es das
Einstiegsskript des Backends, ein nachträglich ausgeführter Befehl hat es
nicht und scheitert sonst mit „password authentication failed“.

## Was hier fehlt

- **E-Mails:** Es ist kein Mailserver eingetragen. Für Tests kann das
  Mailpit-Testpostfach aus `gruene/instanz/testpostfach.yml` ergänzt werden.
- **Sherpa-Abgleich alle 15 Minuten:** Der cron-Eintrag aus `instanz.sh`
  läuft hier nicht. Bei Bedarf als *Schedule* in Dokploy anlegen.
- **Sicherungen:** Dokploy kann Volumes sichern; alternativ `pg_dump` im
  Container `postgres`.
