#!/usr/bin/env python3
"""Erzeugt erfundene Testdaten für die Sherpa-Anbindung (Wunsch 3, 4, 6, 8, Ä7).

Sherpa ist die Mitgliederdatenbank. Auf der Test-VM gibt es keine Verbindung
dorthin. Der Sherpa-Adapter des Backends liest stattdessen die Datei, die
dieses Skript schreibt:

    openslides-backend/openslides_backend/services/sherpa/testdaten.json

Alle Personen sind erfunden. Die Zufallsgeneratoren haben feste Startwerte,
das Ergebnis ist also bei jedem Aufruf gleich.

- Der erste Teil (vier Landesverbände, 290 Mitglieder) läuft mit STARTWERT.
- Die Ergänzungen für den Sherpa-Import (Änderungswunsch Ä7) laufen mit
  STARTWERT_ERGAENZUNG: die übrigen zwölf Landesverbände, BDK- und
  LDK-Antragskommissionen, weitere BAGs und LAGs.

So bleiben die bisherigen Mitglieder genau gleich, auch ihre bisherigen
Rollen. Sie bekommen höchstens neue Rollen dazu.

Aufruf aus dem Wurzelverzeichnis des Repos:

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
STARTWERT_ERGAENZUNG = 20261208

LANDESVERBAENDE = {
    "th": ("Thüringen", ["Erfurt", "Jena", "Weimar", "Gotha", "Ilm-Kreis"]),
    "sn": ("Sachsen", ["Leipzig", "Dresden", "Chemnitz", "Görlitz"]),
    "he": ("Hessen", ["Frankfurt", "Kassel", "Darmstadt", "Marburg-Biedenkopf"]),
    "be": ("Berlin", ["Friedrichshain-Kreuzberg", "Pankow", "Neukölln"]),
}
# Ä7: die übrigen zwölf Landesverbände, je mit zwei bis drei Kreisverbänden
WEITERE_LANDESVERBAENDE = {
    "bw": ("Baden-Württemberg", ["Stuttgart", "Freiburg", "Tübingen"]),
    "by": ("Bayern", ["München", "Nürnberg", "Regensburg"]),
    "bb": ("Brandenburg", ["Potsdam", "Cottbus"]),
    "hb": ("Bremen", ["Bremen-Mitte", "Bremerhaven"]),
    "hh": ("Hamburg", ["Altona", "Eimsbüttel", "Hamburg-Nord"]),
    "mv": ("Mecklenburg-Vorpommern", ["Rostock", "Schwerin"]),
    "ni": ("Niedersachsen", ["Hannover", "Göttingen", "Osnabrück"]),
    "nw": ("Nordrhein-Westfalen", ["Köln", "Münster", "Bielefeld"]),
    "rp": ("Rheinland-Pfalz", ["Mainz", "Trier"]),
    "sl": ("Saarland", ["Saarbrücken", "Saarlouis"]),
    "st": ("Sachsen-Anhalt", ["Halle (Saale)", "Magdeburg"]),
    "sh": ("Schleswig-Holstein", ["Kiel", "Lübeck", "Flensburg"]),
}
ALLE_LANDESVERBAENDE = {**LANDESVERBAENDE, **WEITERE_LANDESVERBAENDE}
# Mitglieder je Kreisverband (der Rest bekommt 16, in den weiteren
# Landesverbänden 10)
KV_GROESSE = {"Erfurt": 30, "Jena": 22, "Leipzig": 24, "Frankfurt": 22}
KV_GROESSE_ERGAENZUNG = {
    "Stuttgart": 12,
    "Freiburg": 12,
    "München": 14,
    "Köln": 14,
    "Hannover": 12,
    "Altona": 12,
    "Münster": 12,
}
LAGS = ["Europa", "Frieden & Internationales", "Soziales", "Digitales"]
# Ä7: Die weiteren Landesverbände haben je drei LAGs aus diesem Vorrat.
LAG_VORRAT = [
    "Europa",
    "Frieden & Internationales",
    "Soziales",
    "Digitales",
    "Energie",
    "Mobilität",
    "Bildung",
    "Frauenpolitik",
    "Queer",
    "Wirtschaft & Finanzen",
    "Gesundheit",
    "Migration & Flucht",
    "Ländliche Räume",
    "Kultur",
]
BAGS = [
    "Europa",
    "Frieden & Internationales",
    "Energie",
    "Digitales & Medien",
    "Frauenpolitik",
]
# Ä7: weitere BAGs. Die ersten fünf BAGs haben stellvertretende
# Sprecher*innen, von den weiteren nur die in BAGS_MIT_STELLVERTRETUNG.
WEITERE_BAGS = [
    "Behindertenpolitik",
    "Bildung",
    "Christ*innen",
    "Demokratie & Recht",
    "Gesundheit",
    "Kultur",
    "Ländliche Räume",
    "Migration & Flucht",
    "Mobilität",
    "Planen Bauen Wohnen",
    "Queer",
    "Soziales",
    "Tierschutzpolitik",
    "Wirtschaft & Finanzen",
    "Wissenschaft & Hochschule",
]
BAGS_MIT_STELLVERTRETUNG = set(BAGS) | {
    "Bildung",
    "Gesundheit",
    "Migration & Flucht",
    "Mobilität",
    "Queer",
    "Wirtschaft & Finanzen",
}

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

# Ä7: Gruppen, die der Sherpa-Import je Gliederung anbietet. Der Schlüssel
# "mitglieder" steht für alle Mitglieder der Gliederung. Die übrigen Gruppen
# umfassen die Mitglieder mit einer ihrer Rollen ("roles"). Die Rollen kennt
# nur der Testdaten-Adapter, der Katalog gibt sie nicht heraus.
ALLE_MITGLIEDER = "Alle Mitglieder der Gliederung"
VORSTAND_UND_KOMMISSIONEN = "Vorstand und Kommissionen"


def schluessel(text: str) -> str:
    text = text.lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("ı", "i")):
        text = text.replace(alt, neu)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "-".join("".join(c if c.isalnum() else " " for c in text).split())


def main() -> None:
    rng = random.Random(STARTWERT)
    rng2 = random.Random(STARTWERT_ERGAENZUNG)
    lags = {lv_kuerzel: LAGS for lv_kuerzel in LANDESVERBAENDE}
    for lv_kuerzel in WEITERE_LANDESVERBAENDE:
        lags[lv_kuerzel] = sorted(rng2.sample(LAG_VORRAT, 3), key=schluessel)

    gliederungen: list[dict] = [
        {"key": "bv", "name": "Bundesverband", "type": "Bundesverband"},
        {"key": "gj-bv", "name": "Grüne Jugend Bundesverband", "type": "Grüne Jugend"},
    ]
    rollen: list[dict] = []

    def rolle(key: str, name: str, kategorie: str) -> str:
        rollen.append({"key": key, "name": name, "category": kategorie})
        return key

    rolle("bv-vorstand", "Bundesvorstand", "Vorstände")
    for lv_kuerzel, (lv_name, kvs) in ALLE_LANDESVERBAENDE.items():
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
    for lv_kuerzel, (lv_name, kvs) in ALLE_LANDESVERBAENDE.items():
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
    for lv_kuerzel, (lv_name, _) in ALLE_LANDESVERBAENDE.items():
        for lag in lags[lv_kuerzel]:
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
    for bag in BAGS + WEITERE_BAGS:
        k = schluessel(bag)
        rolle(f"bag-{k}", f"BAG {bag}", "Arbeitsgemeinschaften")
        rolle(f"bag-{k}-sprecher", f"Sprecher*innen BAG {bag}", "Arbeitsgemeinschaften")
        if bag in BAGS_MIT_STELLVERTRETUNG:
            rolle(
                f"bag-{k}-stellv-sprecher",
                f"stellv. Sprecher*innen BAG {bag}",
                "Arbeitsgemeinschaften",
            )
    rolle("mdb", "Abgeordnete Bundestag", "Mandate")
    rolle("mdep", "Abgeordnete Europäisches Parlament", "Mandate")
    for lv_kuerzel, (lv_name, kvs) in ALLE_LANDESVERBAENDE.items():
        rolle(f"mdl-{lv_kuerzel}", f"Abgeordnete Landtag {lv_name}", "Mandate")
        for kv in kvs:
            rolle(
                f"kommunal-{schluessel(kv)}",
                f"Kommunales Mandat KV {kv}",
                "Mandate",
            )
    for lv_kuerzel, (lv_name, kvs) in ALLE_LANDESVERBAENDE.items():
        for kv in kvs:
            k = schluessel(kv)
            rolle(f"bdk-delegiert-{k}", f"Delegierte BDK (KV {kv})", "Delegierte")
            rolle(
                f"bdk-ersatz-{k}",
                f"Ersatzdelegierte BDK (KV {kv})",
                "Delegierte",
            )
    rolle("bdk-antragskommission", "BDK-Antragskommission", "Kommissionen")
    for lv_kuerzel, (lv_name, _) in ALLE_LANDESVERBAENDE.items():
        rolle(
            f"lv-{lv_kuerzel}-ldk-antragskommission",
            f"LDK-Antragskommission LV {lv_name}",
            "Kommissionen",
        )

    # Mitglieder
    mitglieder: list[dict] = []
    vergeben: set[str] = set()
    nummer = 1000000

    def neue_mitglieder(
        zufall: random.Random, landesverbaende: dict, groessen: dict, standard: int
    ) -> None:
        nonlocal nummer
        for lv_kuerzel, (lv_name, kvs) in landesverbaende.items():
            for kv in kvs:
                for _ in range(groessen.get(kv, standard)):
                    nummer += 1
                    wurf = zufall.random()
                    if wurf < 0.47:
                        geschlecht, vorname = "female", zufall.choice(VORNAMEN_W)
                    elif wurf < 0.92:
                        geschlecht, vorname = "male", zufall.choice(VORNAMEN_M)
                    elif wurf < 0.96:
                        geschlecht, vorname = "diverse", zufall.choice(VORNAMEN_OFFEN)
                    else:
                        geschlecht = "none"
                        vorname = zufall.choice(VORNAMEN_OFFEN + VORNAMEN_W + VORNAMEN_M)
                    nachname = zufall.choice(NACHNAMEN)
                    basis = f"{schluessel(vorname)}.{schluessel(nachname)}".replace(
                        "-", ""
                    )
                    name, zaehler = basis, 1
                    while name in vergeben:
                        zaehler += 1
                        name = f"{basis}{zaehler}"
                    vergeben.add(name)
                    jugend = zufall.random() < 0.18
                    ohne_netz = zufall.random() < 0.04
                    mitglieder.append(
                        {
                            "member_number": str(nummer),
                            "sso_id": (
                                None
                                if ohne_netz
                                else str(
                                    uuid.UUID(int=zufall.getrandbits(128), version=4)
                                )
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
        zufall: random.Random,
        kandidaten: list[dict],
        rolle_key: str,
        anzahl: int,
        frauen: int = 0,
    ) -> list[dict]:
        """Gibt anzahl Personen die Rolle, davon mindestens frauen Frauen."""
        frei = [m for m in kandidaten if rolle_key not in m["roles"]]
        weiblich = [m for m in frei if m["gender"] == "female"]
        auswahl = zufall.sample(weiblich, min(frauen, len(weiblich)))
        rest = [m for m in frei if m not in auswahl]
        auswahl += zufall.sample(rest, min(anzahl - len(auswahl), len(rest)))
        for m in auswahl:
            m["roles"].append(rolle_key)
        return auswahl

    def landesverband(
        zufall: random.Random, im_lv: list[dict], lv_kuerzel: str, kvs: list[str]
    ) -> None:
        """Vorstände, Mandate, Delegierte und LAGs eines Landesverbands."""
        vorstand = verteile(zufall, im_lv, f"lv-{lv_kuerzel}-vorstand", 6, frauen=3)
        verteile(zufall, vorstand, f"lv-{lv_kuerzel}-sprecher", 2, frauen=1)
        verteile(zufall, im_lv, f"mdl-{lv_kuerzel}", 3, frauen=2)
        for kv in kvs:
            k = schluessel(kv)
            im_kv = [m for m in im_lv if m["_kv"] == k]
            kv_vorstand = verteile(zufall, im_kv, f"kv-{k}-vorstand", 5, frauen=3)
            verteile(zufall, kv_vorstand, f"kv-{k}-sprecher", 2, frauen=1)
            verteile(zufall, im_kv, f"kommunal-{k}", 3, frauen=1)
            # Delegierte: höchstens die Hälfte ohne Frauen, dazu Ersatz
            plaetze = 4 if len(im_kv) >= 20 else 2
            delegierte = verteile(
                zufall, im_kv, f"bdk-delegiert-{k}", plaetze, frauen=plaetze // 2
            )
            verteile(
                zufall,
                [m for m in im_kv if m not in delegierte],
                f"bdk-ersatz-{k}",
                3,
                frauen=2,
            )
        for lag in lags[lv_kuerzel]:
            lk = schluessel(lag)
            lag_mitglieder = verteile(
                zufall, im_lv, f"lag-{lv_kuerzel}-{lk}", 8, frauen=4
            )
            verteile(
                zufall, lag_mitglieder, f"lag-{lv_kuerzel}-{lk}-sprecher", 2, frauen=1
            )

    def aus_passenden_lags(kandidaten: list[dict], bk: str) -> list[dict]:
        """BAG-Mitglieder kommen bevorzugt aus den passenden LAGs."""
        return [
            m
            for m in kandidaten
            if any(r.startswith("lag-") and r.endswith(f"-{bk}") for r in m["roles"])
        ]

    # Erster Teil: unverändert, mit STARTWERT
    neue_mitglieder(rng, LANDESVERBAENDE, KV_GROESSE, 16)
    alle = list(mitglieder)
    for lv_kuerzel, (_, kvs) in LANDESVERBAENDE.items():
        landesverband(rng, [m for m in alle if m["_lv"] == lv_kuerzel], lv_kuerzel, kvs)
    for bag in BAGS:
        bk = schluessel(bag)
        bag_mitglieder = verteile(
            rng, aus_passenden_lags(alle, bk), f"bag-{bk}", 10, frauen=5
        )
        bag_mitglieder += verteile(rng, alle, f"bag-{bk}", 4, frauen=2)
        sprecher = verteile(rng, bag_mitglieder, f"bag-{bk}-sprecher", 2, frauen=1)
        verteile(
            rng,
            [m for m in bag_mitglieder if m not in sprecher],
            f"bag-{bk}-stellv-sprecher",
            2,
            frauen=1,
        )
    verteile(rng, alle, "bv-vorstand", 6, frauen=3)
    verteile(rng, alle, "mdb", 5, frauen=3)
    verteile(rng, alle, "mdep", 2, frauen=1)

    # Ergänzungen (Ä7), mit STARTWERT_ERGAENZUNG
    neue_mitglieder(rng2, WEITERE_LANDESVERBAENDE, KV_GROESSE_ERGAENZUNG, 10)
    neu = [m for m in mitglieder if m["_lv"] in WEITERE_LANDESVERBAENDE]
    for lv_kuerzel, (_, kvs) in WEITERE_LANDESVERBAENDE.items():
        landesverband(
            rng2, [m for m in neu if m["_lv"] == lv_kuerzel], lv_kuerzel, kvs
        )
    for bag in BAGS:
        # Die bisherigen BAGs bekommen Mitglieder aus den weiteren
        # Landesverbänden dazu.
        verteile(rng2, neu, f"bag-{schluessel(bag)}", 3, frauen=2)
    for bag in WEITERE_BAGS:
        bk = schluessel(bag)
        bag_mitglieder = verteile(
            rng2, aus_passenden_lags(mitglieder, bk), f"bag-{bk}", 6, frauen=3
        )
        bag_mitglieder += verteile(rng2, mitglieder, f"bag-{bk}", 6, frauen=3)
        sprecher = verteile(rng2, bag_mitglieder, f"bag-{bk}-sprecher", 2, frauen=1)
        if bag in BAGS_MIT_STELLVERTRETUNG:
            verteile(
                rng2,
                [m for m in bag_mitglieder if m not in sprecher],
                f"bag-{bk}-stellv-sprecher",
                2,
                frauen=1,
            )
    verteile(rng2, mitglieder, "bdk-antragskommission", 7, frauen=4)
    for lv_kuerzel in ALLE_LANDESVERBAENDE:
        verteile(
            rng2,
            [m for m in mitglieder if m["_lv"] == lv_kuerzel],
            f"lv-{lv_kuerzel}-ldk-antragskommission",
            5,
            frauen=3,
        )

    reihenfolge = {r["key"]: i for i, r in enumerate(rollen)}
    for m in mitglieder:
        del m["_lv"], m["_kv"]
        m["roles"].sort(key=reihenfolge.__getitem__)

    # Gruppen für den Sherpa-Import (Ä7)
    gruppen: list[dict] = []

    def gruppe(
        gliederung: str,
        key: str,
        name: str,
        kategorie: str | None = None,
        rollen_keys: list[str] | None = None,
    ) -> None:
        eintrag = {"unit": gliederung, "key": key, "name": name}
        if kategorie:
            eintrag["category"] = kategorie
        if rollen_keys is not None:
            eintrag["roles"] = rollen_keys
        gruppen.append(eintrag)

    gruppe("bv", "mitglieder", ALLE_MITGLIEDER)
    gruppe(
        "bv", "vorstand", "Bundesvorstand", VORSTAND_UND_KOMMISSIONEN, ["bv-vorstand"]
    )
    gruppe(
        "bv",
        "bdk-antragskommission",
        "BDK-Antragskommission",
        VORSTAND_UND_KOMMISSIONEN,
        ["bdk-antragskommission"],
    )
    for bag in sorted(BAGS + WEITERE_BAGS, key=schluessel):
        bk = schluessel(bag)
        gruppe(
            "bv",
            f"bag-{bk}",
            f"Mitglieder der BAG {bag}",
            "Bundesarbeitsgemeinschaften",
            [f"bag-{bk}"],
        )
        gruppe(
            "bv",
            f"bag-{bk}-sprecher",
            f"Sprecher*innen-Team der BAG {bag}",
            "Bundesarbeitsgemeinschaften",
            [f"bag-{bk}-sprecher"]
            + ([f"bag-{bk}-stellv-sprecher"] if bag in BAGS_MIT_STELLVERTRETUNG else []),
        )
    for lv_kuerzel, (_, kvs) in ALLE_LANDESVERBAENDE.items():
        lv = f"lv-{lv_kuerzel}"
        gruppe(lv, "mitglieder", ALLE_MITGLIEDER)
        gruppe(
            lv, "vorstand", "Landesvorstand", VORSTAND_UND_KOMMISSIONEN, [f"{lv}-vorstand"]
        )
        gruppe(
            lv,
            "ldk-antragskommission",
            "LDK-Antragskommission",
            VORSTAND_UND_KOMMISSIONEN,
            [f"{lv}-ldk-antragskommission"],
        )
        for lag in sorted(lags[lv_kuerzel], key=schluessel):
            lk = schluessel(lag)
            gruppe(
                lv,
                f"lag-{lk}",
                f"Mitglieder der LAG {lag}",
                "Landesarbeitsgemeinschaften",
                [f"lag-{lv_kuerzel}-{lk}"],
            )
            gruppe(
                lv,
                f"lag-{lk}-sprecher",
                f"Sprecher*innen-Team der LAG {lag}",
                "Landesarbeitsgemeinschaften",
                [f"lag-{lv_kuerzel}-{lk}-sprecher"],
            )
        for kv in kvs:
            k = f"kv-{schluessel(kv)}"
            gruppe(k, "mitglieder", ALLE_MITGLIEDER)
            gruppe(
                k, "vorstand", "Kreisvorstand", VORSTAND_UND_KOMMISSIONEN, [f"{k}-vorstand"]
            )

    daten = {
        "description": (
            "Erfundene Testdaten für die Sherpa-Anbindung. Alle Personen sind "
            "frei erfunden. Erzeugt mit gruene/sherpa/testdaten-erzeugen.py, "
            "bitte nicht von Hand ändern."
        ),
        "genders": GESCHLECHTER,
        "units": gliederungen,
        "roles": rollen,
        "groups": gruppen,
        "members": mitglieder,
    }
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(
        json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(
        f"{len(mitglieder)} Mitglieder, {len(gliederungen)} Gliederungen, "
        f"{len(rollen)} Rollen, {len(gruppen)} Gruppen -> {ZIEL}"
    )


if __name__ == "__main__":
    main()
