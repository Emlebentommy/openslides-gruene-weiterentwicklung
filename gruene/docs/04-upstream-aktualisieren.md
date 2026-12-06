# 4. Neue OpenSlides-Version übernehmen

OpenSlides veröffentlicht regelmäßig neue Versionen mit Fehlerbehebungen und
Sicherheitsupdates. So übernimmst du sie, ohne eigene Weiterentwicklungen zu
verlieren.

## Wie das funktioniert

```text
upstream:  4.3.9 ─────────────── 4.3.10 ──────────────── 4.3.11
              \                     \                       \
main:          ●── eigene ── eigene ──●── eigene ─────────────●
                   Änderung  Änderung  (Merge)                 (Merge)
```

- Der Branch **`upstream`** enthält nur die offiziellen Stände, einen Commit
  pro Version. Das Skript `gruene/scripts/upstream-sync.sh` erzeugt diese
  Commits.
- **`main`** übernimmt einen neuen Stand per `git merge upstream`. Git spielt
  dabei nur die Änderungen zwischen den beiden offiziellen Versionen ein. Eure
  eigenen Änderungen bleiben erhalten. Einen Konflikt gibt es nur dort, wo
  OpenSlides und ihr dieselbe Stelle geändert habt.

## Schritt für Schritt

Am besten in der VM, im Repo-Verzeichnis.

### 1. Neue Version heraussuchen

Neue Versionen und Änderungen stehen unter
<https://github.com/OpenSlides/OpenSlides/releases> und in
[`CHANGELOG.md`](../../CHANGELOG.md). Hinweise zu Unverträglichkeiten stehen
in [`INSTALL.md`](../../INSTALL.md), Abschnitt *Incompatibilities*. Bei einem
Sprung der zweiten Stelle (z. B. 4.3 → 4.4) unbedingt dort nachlesen.

Alle verfügbaren Versionen:

```bash
git ls-remote --tags https://github.com/OpenSlides/OpenSlides.git | grep -o 'refs/tags/4\..*' | sort -V | tail
```

### 2. Sicherung anlegen

```bash
gruene/scripts/instanz.sh sicherung
```

### 3. Neue Version in den Branch `upstream` holen

```bash
git checkout main
git pull
gruene/scripts/upstream-sync.sh 4.3.10
git push origin upstream
```

Das Skript lädt die Version samt allen Diensten und legt sie als einen Commit
auf `upstream` ab. Dein Arbeitsverzeichnis bleibt dabei unverändert.

### 4. In `main` übernehmen

Am besten über einen eigenen Branch mit Pull Request:

```bash
git checkout -b update/4.3.10
git merge upstream
```

**Ohne Konflikte** ist der Merge sofort fertig.

**Mit Konflikten** nennt Git die betroffenen Dateien (`git status`). In jeder
Datei stehen beide Fassungen zwischen `<<<<<<<` und `>>>>>>>`. Behalte die
neue OpenSlides-Fassung und baue eure Änderung (zu finden über die
`GRUENE:`-Markierungen) wieder ein. Danach:

```bash
git add <datei>
git commit
```

Hilfreich dabei: `git diff upstream~1 upstream -- <datei>` zeigt, was
OpenSlides an der Datei geändert hat.

### 5. Testen und übernehmen

```bash
gruene/scripts/instanz.sh aktualisieren
```

Das baut geänderte Dienste neu, lädt die neuen offiziellen Images, startet
alles und führt nötige Datenbank-Migrationen aus. Ausprobieren, dann:

```bash
git push -u origin update/4.3.10
```

und auf GitHub einen Pull Request nach `main` öffnen.

### Falls etwas schiefgeht

- Merge abbrechen, solange er nicht committet ist: `git merge --abort`
- Datenbank zurückspielen: `gruene/scripts/instanz.sh wiederherstellen <sicherung>`
- Zurück zum alten Stand: `git checkout main` und
  `gruene/scripts/instanz.sh start`. Achtung: Hat das Update die Datenbank
  migriert, braucht der alte Stand auch die alte Sicherung.

## Was das Sync-Skript am offiziellen Stand verändert

Fast nichts. Entfernt werden nur:

- `.git`-Verzeichnisse und `.gitmodules` (die Dienste sind hier normale
  Verzeichnisse statt Submodule)
- `.github/workflows` im Wurzelverzeichnis (die offiziellen GitHub-Actions
  bauen und veröffentlichen Images und gehören nicht in dieses Repo)

Welche Commits der einzelnen Dienste enthalten sind, steht in der
Commit-Nachricht des jeweiligen `upstream`-Commits.
