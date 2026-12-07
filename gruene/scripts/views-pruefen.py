#!/usr/bin/env python3
"""Prüft, ob eine Migration alle Datenbank-Views neu anlegt, die es braucht.

Aufruf (macht datenmodell.sh erzeugen):

    views-pruefen.py <altes schema_relational.sql> <neues schema_relational.sql> \
        <schema_diff.sql der neuen Migration> [--ergaenzen]

Jede Sammlung hat eine Tabelle <name>_t und eine View <name> mit
"SELECT *" und berechneten Spalten (z. B. Listen aus n:m-Tabellen). Die
View muss die Migration neu anlegen, wenn
- sich ihre Definition geändert hat (neue berechnete Spalte) oder
- sich ihre Tabelle geändert hat, denn "SELECT *" nimmt nur die Spalten auf,
  die es beim Anlegen der View gab.

Der Generator von Upstream (sql_diff_generator.py) vergisst bei einer neuen
n:m-Beziehung zwischen zwei bestehenden Sammlungen die View einer Seite
(gesehen bei meeting_user.gruene_sherpa_group_ids). Ohne sie stürzt der
Autoupdate-Dienst ab, weil die Spalte fehlt.

Mit --ergaenzen schreibt das Skript fehlende Views ans Ende von
schema_diff.sql, so wie der Generator sie schreiben würde. Rückgabewert 1,
wenn etwas fehlt und nicht ergänzt wurde.
"""

import re
import sys
from pathlib import Path

# A view statement contains no semicolon before its end. Comments on its
# columns follow directly.
VIEW_RE = re.compile(
    r'^CREATE VIEW "(?P<name>[^"]+)" AS [^;]*;\n'
    r'(?:\n?comment on column "(?P=name)"\.[^\n]*\n)*',
    re.M,
)
TABLE_RE = re.compile(r"^CREATE TABLE (?P<name>\w+)_t \(.*?^\);\n", re.M | re.S)
DROP_RE = re.compile(r'^DROP VIEW IF EXISTS "(?P<name>[^"]+)";', re.M)
VIEWS_SECTION = "-- VIEWS UPDATE SECTION --\n"


def blocks(regex: re.Pattern[str], text: str) -> dict[str, str]:
    return {m.group("name"): m.group(0) for m in regex.finditer(text)}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    complete = "--ergaenzen" in sys.argv[1:]
    if len(args) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    old, new, diff_path = (Path(a) for a in args)
    old_text, new_text = old.read_text(), new.read_text()
    diff = diff_path.read_text()

    old_views, new_views = blocks(VIEW_RE, old_text), blocks(VIEW_RE, new_text)
    old_tables, new_tables = blocks(TABLE_RE, old_text), blocks(TABLE_RE, new_text)
    if not new_views or not new_tables:
        print("Keine Views oder Tabellen im neuen Schema gefunden.", file=sys.stderr)
        return 2

    needed = {
        name
        for name, view in new_views.items()
        if old_views.get(name) != view or old_tables.get(name) != new_tables.get(name)
    }
    recreated = {m.group("name") for m in DROP_RE.finditer(diff)}
    missing = sorted(needed - recreated)
    if not missing:
        print(f"Views: Die Migration legt alle nötigen Views neu an ({', '.join(sorted(needed)) or 'keine'}).")
        return 0
    if not complete:
        print(
            "Die Migration legt diese Views nicht neu an, obwohl sie sich geändert haben: "
            + ", ".join(missing),
            file=sys.stderr,
        )
        return 1
    if VIEWS_SECTION not in diff:
        diff = diff.rstrip("\n") + "\n\n" + VIEWS_SECTION
    addition = "".join(f'DROP VIEW IF EXISTS "{name}";\n\n{new_views[name]}' for name in missing)
    diff_path.write_text(diff.rstrip("\n") + "\n" + addition)
    print("Views: in schema_diff.sql ergänzt (vom Generator vergessen): " + ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
