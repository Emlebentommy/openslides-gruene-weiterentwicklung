#!/usr/bin/env python3
"""Erzeugt erfundene Testdaten für die Sherpa-Anbindung (Wunsch 3, 4, 6, 8).

Sherpa ist die Mitgliederdatenbank. Auf der Test-VM gibt es keine Verbindung
dorthin. Der Sherpa-Adapter des Backends liest stattdessen die Datei, die
dieses Skript schreibt:

    openslides-backend/openslides_backend/services/sherpa/testdaten.json

Alle Personen sind erfunden. Der Zufallsgenerator hat einen festen Startwert,
das Ergebnis ist also bei jedem Aufruf gleich. Aufruf aus dem Wurzelverzeichnis
des Repos:

    python3 gruene/sherpa/testdaten-erzeugen.py
"""

import json
import random
import unicodedata
import uuid
from pathlib import Path

ZIEL = (
    Path(__file__).resolve().parents[2]
    / "openslides-backend/openslides_backend/services/sherpa/testdaten.json"
)
STARTWERT = 20261207

LANDESVERBAENDE = {
    "th": ("Thüringen", ["Erfurt", "Jena", "Weimar", "Gotha", "Ilm-Kreis"]),
    "sn": ("Sachsen", ["Leipzig", "Dresden", "Chemnitz", "Görlitz"]),
    "he": ("Hessen", ["Frankfurt", "Kassel", "Darmstadt", "Marburg-Biedenkopf"]),
    "be": ("Berlin", ["Friedrichshain-Kreuzberg", "Pankow", "Neukölln"]),
}
# Mitglieder je Kreisverband (der Rest bekommt 16)
KV_GROESSE = {"Erfurt": 30, "Jena": 22, "Leipzig": 24, "Frankfurt": 22}
LAGS = ["Europa", "Frieden & Internationales", "Soziales", "Digitales"]
BAGS = [
    "Europa",
    "Frieden & Internationales",
    "Energie",
    "Digitales & Medien",
    "Frauenpolitik",
]

VORNAMEN_W = (
    "Anna Lena Marie Sophie Laura Julia Hannah Lea Mia Emma Clara Paula Johanna "
    "Katharina Sarah Lisa Miriam Ronja Greta Ida Frieda Nele Jana Sandra Petra Ute "
    "Birgit Heike Sabine Claudia Kerstin Monika Renate Anke Svenja Merle Theresa "
    "Franziska Carolin Selin Aylin Zeynep Olga Irina Agnieszka Mariam Luise Marta"
).split()
VORNAMEN_M = (
    "Lukas Jonas Felix Paul Leon Max Ben Elias Noah Tim Jan Tobias Florian Simon "
    "David Moritz Philipp Niklas Fabian Matthias Thomas Michael Andreas Stefan "
    "Frank Jürgen Klaus Uwe Wolfgang Dieter Peter Martin Christian Sebastian "
    "Daniel Markus Ole Hannes Emil Anton Mehmet Ali Can Yusuf Pawel Dmitri Omar"
).split()
VORNAMEN_OFFEN = "Alex Kim Robin Sascha Charlie Luca Noa Jona Mika Toni Sam Kai".split()
NACHNAMEN = (
    "Müller Schmidt Schneider Fischer Weber Meyer Wagner Becker Schulz Hoffmann "
    "Schäfer Koch Bauer Richter Klein Wolf Schröder Neumann Schwarz Zimmermann "
    "Braun Krüger Hofmann Hartmann Lange Schmitt Werner Schmitz Krause Meier "
    "Lehmann Schmid Schulze Maier Köhler Herrmann König Walter Mayer Huber Kaiser "
    "Fuchs Peters Lang Scholz Möller Weiß Jung Hahn Schubert Vogel Friedrich "
    "Keller Günther Frank Berger Winkler Roth Beck Lorenz Baumann Franke Albrecht "
    "Schuster Ludwig Böhm Winter Kraus Schumacher Krämer Vogt Stein Jäger Otto "
    "Sommer Groß Seidel Heinrich Brandt Haas Schreiber Graf Schulte Dietrich "
    "Ziegler Kuhn Pohl Engel Horn Busch Bergmann Voigt Sauer Arnold Pfeiffer "
    "Yılmaz Kaya Demir Nowak Kowalski Petrović Nguyen Rossi Öztürk Lindner"
).split()

GESCHLECHTER = [
    {"key": "female", "name": "weiblich"},
    {"key": "male", "name": "männlich"},
    {"key": "diverse", "name": "divers"},
    {"key": "none", "name": "keine Angabe"},
]


def schluessel(text: str) -> str:
    text = text.lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("ı", "i")):
        text = text.replace(alt, neu)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "-".join("".join(c if c.isalnum() else " " for c in text).split())


def main() -> None:
    rng = random.Random(STARTWERT)
    gliederungen: list[dict] = [
        {"key": "bv", "name": "Bundesverband", "type": "Bundesverband"},
        {"key": "gj-bv", "name": "Grüne Jugend Bundesverband", "type": "Grüne Jugend"},
    ]
    rollen: list[dict] = []

    def rolle(key: str, name: str, kategorie: str) -> str:
        rollen.append({"key": key, "name": name, "category": kategorie})
        return key

    rolle("bv-vorstand", "Bundesvorstand", "Vorstände")
    for lv_kuerzel, (lv_name, kvs) in LANDESVERBAENDE.items():
        gliederungen.append(
            {
                "key": f"lv-{lv_kuerzel}",
                "name": f"LV {lv_name}",
                "type": "Landesverband",
                "parent": "bv",
            }
        )
        gliederungen.append(
            {
                "key": f"gj-{lv_kuerzel}",
                "name": f"Grüne Jugend {lv_name}",
                "type": "Grüne Jugend",
                "parent": "gj-bv",
            }
        )
        for kv in kvs:
            gliederungen.append(
                {
                    "key": f"kv-{schluessel(kv)}",
                    "name": f"KV {kv}",
                    "type": "Kreisverband",
                    "parent": f"lv-{lv_kuerzel}",
                }
            )
    for lv_kuerzel, (lv_name, kvs) in LANDESVERBAENDE.items():
        rolle(f"lv-{lv_kuerzel}-vorstand", f"Landesvorstand LV {lv_name}", "Vorstände")
        rolle(
            f"lv-{lv_kuerzel}-sprecher",
            f"Landessprecher*innen LV {lv_name}",
            "Vorstände",
        )
        for kv in kvs:
            k = schluessel(kv)
            rolle(f"kv-{k}-vorstand", f"Kreisvorstand KV {kv}", "Vorstände")
            rolle(f"kv-{k}-sprecher", f"Sprecher*innen KV {kv}", "Vorstände")
    for lv_kuerzel, (lv_name, _) in LANDESVERBAENDE.items():
        for lag in LAGS:
            k = schluessel(lag)
            rolle(
                f"lag-{lv_kuerzel}-{k}",
                f"LAG {lag} ({lv_name})",
                "Arbeitsgemeinschaften",
            )
            rolle(
                f"lag-{lv_kuerzel}-{k}-sprecher",
                f"Sprecher*innen LAG {lag} ({lv_name})",
                "Arbeitsgemeinschaften",
            )
    for bag in BAGS:
        k = schluessel(bag)
        rolle(f"bag-{k}", f"BAG {bag}", "Arbeitsgemeinschaften")
        rolle(f"bag-{k}-sprecher", f"Sprecher*innen BAG {bag}", "Arbeitsgemeinschaften")
        rolle(
            f"bag-{k}-stellv-sprecher",
            f"stellv. Sprecher*innen BAG {bag}",
            "Arbeitsgemeinschaften",
        )
    rolle("mdb", "Abgeordnete Bundestag", "Mandate")
    rolle("mdep", "Abgeordnete Europäisches Parlament", "Mandate")
    for lv_kuerzel, (lv_name, kvs) in LANDESVERBAENDE.items():
        rolle(f"mdl-{lv_kuerzel}", f"Abgeordnete Landtag {lv_name}", "Mandate")
        for kv in kvs:
            rolle(
                f"kommunal-{schluessel(kv)}",
                f"Kommunales Mandat KV {kv}",
                "Mandate",
            )
    for lv_kuerzel, (lv_name, kvs) in LANDESVERBAENDE.items():
        for kv in kvs:
            k = schluessel(kv)
            rolle(f"bdk-delegiert-{k}", f"Delegierte BDK (KV {kv})", "Delegierte")
            rolle(
                f"bdk-ersatz-{k}",
                f"Ersatzdelegierte BDK (KV {kv})",
                "Delegierte",
            )

    # Mitglieder
    mitglieder: list[dict] = []
    vergeben: set[str] = set()
    nummer = 1000000
    for lv_kuerzel, (lv_name, kvs) in LANDESVERBAENDE.items():
        for kv in kvs:
            for _ in range(KV_GROESSE.get(kv, 16)):
                nummer += 1
                wurf = rng.random()
                if wurf < 0.47:
                    geschlecht, vorname = "female", rng.choice(VORNAMEN_W)
                elif wurf < 0.92:
                    geschlecht, vorname = "male", rng.choice(VORNAMEN_M)
                elif wurf < 0.96:
                    geschlecht, vorname = "diverse", rng.choice(VORNAMEN_OFFEN)
                else:
                    geschlecht = "none"
                    vorname = rng.choice(VORNAMEN_OFFEN + VORNAMEN_W + VORNAMEN_M)
                nachname = rng.choice(NACHNAMEN)
                basis = f"{schluessel(vorname)}.{schluessel(nachname)}".replace(
                    "-", ""
                )
                name, zaehler = basis, 1
                while name in vergeben:
                    zaehler += 1
                    name = f"{basis}{zaehler}"
                vergeben.add(name)
                jugend = rng.random() < 0.18
                ohne_netz = rng.random() < 0.04
                mitglieder.append(
                    {
                        "member_number": str(nummer),
                        "sso_id": (
                            None
                            if ohne_netz
                            else str(uuid.UUID(int=rng.getrandbits(128), version=4))
                        ),
                        "gruenes_netz_name": None if ohne_netz else name,
                        "first_name": vorname,
                        "last_name": nachname,
                        "gender": geschlecht,
                        "email": f"{name}@example.org",
                        "units": [f"kv-{schluessel(kv)}", f"lv-{lv_kuerzel}", "bv"]
                        + ([f"gj-{lv_kuerzel}", "gj-bv"] if jugend else []),
                        "roles": [],
                        "_lv": lv_kuerzel,
                        "_kv": schluessel(kv),
                    }
                )

    def verteile(
        kandidaten: list[dict], rolle_key: str, anzahl: int, frauen: int = 0
    ) -> list[dict]:
        """Gibt anzahl Personen die Rolle, davon mindestens frauen Frauen."""
        frei = [m for m in kandidaten if rolle_key not in m["roles"]]
        weiblich = [m for m in frei if m["gender"] == "female"]
        auswahl = rng.sample(weiblich, min(frauen, len(weiblich)))
        rest = [m for m in frei if m not in auswahl]
        auswahl += rng.sample(rest, min(anzahl - len(auswahl), len(rest)))
        for m in auswahl:
            m["roles"].append(rolle_key)
        return auswahl

    alle = mitglieder
    for lv_kuerzel, (_, kvs) in LANDESVERBAENDE.items():
        im_lv = [m for m in alle if m["_lv"] == lv_kuerzel]
        vorstand = verteile(im_lv, f"lv-{lv_kuerzel}-vorstand", 6, frauen=3)
        verteile(vorstand, f"lv-{lv_kuerzel}-sprecher", 2, frauen=1)
        verteile(im_lv, f"mdl-{lv_kuerzel}", 3, frauen=2)
        for kv in kvs:
            k = schluessel(kv)
            im_kv = [m for m in im_lv if m["_kv"] == k]
            kv_vorstand = verteile(im_kv, f"kv-{k}-vorstand", 5, frauen=3)
            verteile(kv_vorstand, f"kv-{k}-sprecher", 2, frauen=1)
            verteile(im_kv, f"kommunal-{k}", 3, frauen=1)
            # Delegierte: höchstens die Hälfte ohne Frauen, dazu Ersatz
            plaetze = 4 if len(im_kv) >= 20 else 2
            delegierte = verteile(
                im_kv, f"bdk-delegiert-{k}", plaetze, frauen=plaetze // 2
            )
            verteile(
                [m for m in im_kv if m not in delegierte],
                f"bdk-ersatz-{k}",
                3,
                frauen=2,
            )
        for lag in LAGS:
            lk = schluessel(lag)
            lag_mitglieder = verteile(im_lv, f"lag-{lv_kuerzel}-{lk}", 8, frauen=4)
            verteile(lag_mitglieder, f"lag-{lv_kuerzel}-{lk}-sprecher", 2, frauen=1)
    for bag in BAGS:
        bk = schluessel(bag)
        # BAG-Mitglieder kommen bevorzugt aus den passenden LAGs
        aus_lags = [
            m
            for m in alle
            if any(r.startswith("lag-") and r.endswith(f"-{bk}") for r in m["roles"])
        ]
        bag_mitglieder = verteile(aus_lags, f"bag-{bk}", 10, frauen=5)
        bag_mitglieder += verteile(alle, f"bag-{bk}", 4, frauen=2)
        sprecher = verteile(bag_mitglieder, f"bag-{bk}-sprecher", 2, frauen=1)
        verteile(
            [m for m in bag_mitglieder if m not in sprecher],
            f"bag-{bk}-stellv-sprecher",
            2,
            frauen=1,
        )
    verteile(alle, "bv-vorstand", 6, frauen=3)
    verteile(alle, "mdb", 5, frauen=3)
    verteile(alle, "mdep", 2, frauen=1)

    reihenfolge = {r["key"]: i for i, r in enumerate(rollen)}
    for m in mitglieder:
        del m["_lv"], m["_kv"]
        m["roles"].sort(key=reihenfolge.__getitem__)

    daten = {
        "description": (
            "Erfundene Testdaten für die Sherpa-Anbindung. Alle Personen sind "
            "frei erfunden. Erzeugt mit gruene/sherpa/testdaten-erzeugen.py, "
            "bitte nicht von Hand ändern."
        ),
        "genders": GESCHLECHTER,
        "units": gliederungen,
        "roles": rollen,
        "members": mitglieder,
    }
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(
        json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(
        f"{len(mitglieder)} Mitglieder, {len(gliederungen)} Gliederungen, "
        f"{len(rollen)} Rollen -> {ZIEL}"
    )


if __name__ == "__main__":
    main()
