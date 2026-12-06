# 1. VM einrichten

OpenSlides läuft in einer Linux-VM auf deinem PC. Darin laufen alle
OpenSlides-Dienste als Docker-Container. Dein PC bleibt dadurch sauber, und
die VM lässt sich jederzeit löschen und neu aufsetzen.

**Empfohlene Größe der VM**

| | Nur betreiben | Auch entwickeln |
|---|---|---|
| CPU-Kerne | 2 | 4 oder mehr |
| Arbeitsspeicher | 4 GB | 8 GB, besser 12–16 GB |
| Festplatte | 30 GB | 60 GB |

Betriebssystem in der VM: **Ubuntu Server 24.04 LTS**.

Es gibt zwei Wege:

- **Weg A (empfohlen): Multipass.** Ein einziger Befehl legt die VM an und
  richtet alles ein. Funktioniert unter Windows, macOS und Linux.
- **Weg B: VirtualBox oder Hyper-V von Hand.** Falls du Multipass nicht
  nutzen kannst oder willst.

---

## Weg A: Multipass

### 1. Multipass installieren

- **Windows:** Installer von <https://canonical.com/multipass/install>.
  - Windows 10/11 **Pro/Enterprise/Education:** Multipass nutzt Hyper-V. Der
    Installer bietet an, Hyper-V einzuschalten (danach Neustart).
  - Windows 10/11 **Home:** Zuerst [VirtualBox](https://www.virtualbox.org/)
    installieren, dann im Multipass-Installer VirtualBox als Treiber wählen.
- **macOS:** Installer von der Seite oben oder `brew install --cask multipass`.
- **Linux:** `sudo snap install multipass`.

### 2. VM anlegen

Die Datei `cloud-init.yaml` sagt Multipass, was in der VM eingerichtet werden
soll: Docker installieren und dieses Repo klonen.

**Windows (PowerShell):**

```powershell
cd $HOME
curl.exe -fsSL -o cloud-init.yaml https://raw.githubusercontent.com/Emlebentommy/openslides-gruene-weiterentwicklung/main/gruene/vm/cloud-init.yaml
multipass launch 24.04 --name openslides --cpus 4 --memory 8G --disk 60G --timeout 1800 --cloud-init cloud-init.yaml
```

**macOS/Linux (Terminal):**

```bash
cd ~
curl -fsSL -o cloud-init.yaml https://raw.githubusercontent.com/Emlebentommy/openslides-gruene-weiterentwicklung/main/gruene/vm/cloud-init.yaml
multipass launch 24.04 --name openslides --cpus 4 --memory 8G --disk 60G --timeout 1800 --cloud-init cloud-init.yaml
```

Das dauert je nach Internetverbindung 5–15 Minuten.

> Tipp: Wenn du dich später mit VS Code per SSH verbinden willst, kannst du
> vorher deinen öffentlichen SSH-Schlüssel in `cloud-init.yaml` eintragen
> (Abschnitt `ssh_authorized_keys`). Das geht aber auch nachträglich, siehe
> unten.

### 3. In die VM wechseln und OpenSlides starten

```bash
multipass shell openslides
```

Du bist jetzt in der VM (Benutzer `ubuntu`). Prüfe kurz, ob die Einrichtung
durchgelaufen ist. Die letzte Zeile sollte „Die VM ist vorbereitet.“ oder den
Starthinweis zeigen:

```bash
tail -n 8 /var/log/openslides-bootstrap.log
```

Dann OpenSlides starten:

```bash
cd ~/openslides-gruene-weiterentwicklung
gruene/scripts/instanz.sh start
```

Beim ersten Start werden die OpenSlides-Images geladen (etwa 2–3 GB). Danach
zeigt das Skript die Adresse und den Benutzernamen an. Weiter geht es mit
[2. OpenSlides betreiben](02-openslides-betreiben.md).

### Nützliche Multipass-Befehle (auf dem PC)

| Befehl | Wirkung |
|---|---|
| `multipass list` | Alle VMs mit Zustand und IP-Adresse |
| `multipass info openslides` | Details, u. a. die IP-Adresse |
| `multipass shell openslides` | In die VM wechseln |
| `multipass stop openslides` / `multipass start openslides` | VM anhalten/starten. OpenSlides startet danach automatisch wieder. |
| `multipass transfer openslides:/home/ubuntu/datei .` | Datei aus der VM auf den PC kopieren |
| `multipass delete openslides` und `multipass purge` | VM **endgültig löschen** (inklusive aller Daten!) |

---

## Weg B: VirtualBox oder Hyper-V von Hand

### 1. Ubuntu Server herunterladen

ISO-Datei „Ubuntu Server 24.04 LTS“ von <https://ubuntu.com/download/server>.

### 2. VM anlegen

**VirtualBox:** „Neu“, Name `openslides`, ISO auswählen, „Unbeaufsichtigte
Installation überspringen“ anhaken, 4 CPUs, 8192 MB RAM, 60 GB Festplatte.

Netzwerk (Einstellungen → Netzwerk → Adapter 1 → NAT → Port-Weiterleitung):

| Name | Protokoll | Host-IP | Host-Port | Gast-Port |
|---|---|---|---|---|
| openslides | TCP | 127.0.0.1 | 8000 | 8000 |
| ssh | TCP | 127.0.0.1 | 2222 | 22 |

Damit erreichst du OpenSlides später auf dem PC unter `https://localhost:8000`
und die VM per SSH mit `ssh -p 2222 <benutzer>@localhost`.

**Hyper-V (Windows Pro):** Hyper-V-Manager → Neu → Virtueller Computer,
Generation 2, 8192 MB RAM (dynamischen Arbeitsspeicher abschalten), Netzwerk
„Default Switch“, 60 GB Festplatte, ISO als Installationsmedium. In den
Einstellungen unter Sicherheit die Vorlage „Microsoft UEFI-Zertifizierungsstelle“
wählen, unter Prozessor 4 Kerne einstellen. Die IP-Adresse der VM zeigt nach
der Installation der Befehl `ip -4 addr` in der VM.

### 3. Ubuntu installieren

Standardeinstellungen übernehmen. Wichtig:

- Benutzernamen und Passwort merken.
- Den Haken bei **„Install OpenSSH server“** setzen.

Nach dem Neustart anmelden (am VM-Fenster oder per SSH).

### 4. VM einrichten und OpenSlides starten

```bash
curl -fsSL -o vm-bootstrap.sh https://raw.githubusercontent.com/Emlebentommy/openslides-gruene-weiterentwicklung/main/gruene/vm/vm-bootstrap.sh
bash vm-bootstrap.sh
```

Das Skript installiert Docker und klont dieses Repo nach
`~/openslides-gruene-weiterentwicklung`. Danach **einmal ab- und wieder
anmelden** (`exit` und neu verbinden), damit du Docker ohne `sudo` nutzen
kannst. Dann:

```bash
cd ~/openslides-gruene-weiterentwicklung
gruene/scripts/instanz.sh start
```

---

## Zugang per SSH und VS Code (zum Entwickeln)

Bequemer als im VM-Fenster arbeitest du mit **VS Code** auf dem PC und der
Erweiterung **„Remote - SSH“**. Der Code liegt und läuft in der VM, du
bearbeitest ihn aber wie lokal.

### 1. SSH-Schlüssel auf dem PC anlegen (falls noch keiner existiert)

```bash
ssh-keygen -t ed25519
```

(Funktioniert auch in der Windows-PowerShell. Alle Fragen mit Enter
bestätigen.)

### 2. Schlüssel in der VM hinterlegen

**Multipass unter Windows (PowerShell):**

```powershell
Get-Content $HOME\.ssh\id_ed25519.pub | multipass exec openslides -- bash -c "cat >> ~/.ssh/authorized_keys"
```

**Multipass unter macOS/Linux:**

```bash
multipass exec openslides -- bash -c "cat >> ~/.ssh/authorized_keys" < ~/.ssh/id_ed25519.pub
```

**VirtualBox/Hyper-V:** `ssh-copy-id -p 2222 <benutzer>@localhost` (macOS/Linux)
oder den Inhalt von `id_ed25519.pub` in der VM an `~/.ssh/authorized_keys`
anhängen.

### 3. SSH-Ziel eintragen

In der Datei `~/.ssh/config` auf dem PC (Windows: `C:\Users\<du>\.ssh\config`):

```text
# Multipass (IP aus "multipass info openslides")
Host openslides-vm
    HostName 172.25.1.23
    User ubuntu

# VirtualBox mit Port-Weiterleitung
#Host openslides-vm
#    HostName localhost
#    Port 2222
#    User <benutzer>
```

Test: `ssh openslides-vm`.

### 4. VS Code verbinden

VS Code → Erweiterung „Remote - SSH“ installieren → `F1` → „Remote-SSH:
Connect to Host…“ → `openslides-vm` → Ordner
`/home/ubuntu/openslides-gruene-weiterentwicklung` öffnen.

## Git in der VM einrichten (zum Hochladen von Änderungen)

Einmalig in der VM:

```bash
git config --global user.name "Vorname Nachname"
git config --global user.email "deine@adresse.de"
```

Zum **Pushen** nach GitHub gibt es zwei einfache Wege:

- **Über VS Code (Remote-SSH):** Beim ersten Push über die
  Quellcodeverwaltung von VS Code meldest du dich im Browser bei GitHub an.
  VS Code reicht die Anmeldung an die VM weiter.
- **Mit eigenem SSH-Schlüssel der VM:** In der VM `ssh-keygen -t ed25519`
  ausführen, den Inhalt von `~/.ssh/id_ed25519.pub` auf GitHub unter
  *Settings → SSH and GPG keys* eintragen und dann:

  ```bash
  cd ~/openslides-gruene-weiterentwicklung
  git remote set-url origin git@github.com:Emlebentommy/openslides-gruene-weiterentwicklung.git
  ```
