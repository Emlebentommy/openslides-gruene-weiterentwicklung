# GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
"""
Small Sherpa catalog with five members for the tests. The tests use it
instead of the big testdaten.json, so that they can name every person.
"""

import json
import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import Any
from unittest import mock

SHERPA_FIXTURE: dict[str, Any] = {
    "description": "Fixture for the backend tests.",
    "genders": [
        {"key": "female", "name": "weiblich"},
        {"key": "male", "name": "männlich"},
        {"key": "diverse", "name": "divers"},
        {"key": "none", "name": "keine Angabe"},
    ],
    "units": [
        {"key": "bv", "name": "Bundesverband", "type": "Bundesverband"},
        {
            "key": "lv-th",
            "name": "LV Thüringen",
            "type": "Landesverband",
            "parent": "bv",
        },
        {"key": "lv-sn", "name": "LV Sachsen", "type": "Landesverband", "parent": "bv"},
        {
            "key": "kv-erfurt",
            "name": "KV Erfurt",
            "type": "Kreisverband",
            "parent": "lv-th",
        },
        {
            "key": "kv-jena",
            "name": "KV Jena",
            "type": "Kreisverband",
            "parent": "lv-th",
        },
        {
            "key": "kv-leipzig",
            "name": "KV Leipzig",
            "type": "Kreisverband",
            "parent": "lv-sn",
        },
    ],
    "roles": [
        {
            "key": "bag-europa",
            "name": "BAG Europa",
            "category": "Arbeitsgemeinschaften",
        },
        {
            "key": "bag-europa-sprecher",
            "name": "Sprecher*innen BAG Europa",
            "category": "Arbeitsgemeinschaften",
        },
        {
            "key": "kv-jena-vorstand",
            "name": "Kreisvorstand KV Jena",
            "category": "Vorstände",
        },
    ],
    "groups": [
        {"unit": "bv", "key": "mitglieder", "name": "Alle Mitglieder der Gliederung"},
        {
            "unit": "bv",
            "key": "bag-europa",
            "name": "Mitglieder der BAG Europa",
            "category": "Bundesarbeitsgemeinschaften",
            "roles": ["bag-europa"],
        },
        {
            "unit": "bv",
            "key": "bag-europa-sprecher",
            "name": "Sprecher*innen-Team der BAG Europa",
            "category": "Bundesarbeitsgemeinschaften",
            "roles": ["bag-europa-sprecher"],
        },
        {
            "unit": "lv-th",
            "key": "mitglieder",
            "name": "Alle Mitglieder der Gliederung",
        },
        {
            "unit": "lv-sn",
            "key": "mitglieder",
            "name": "Alle Mitglieder der Gliederung",
        },
        {
            "unit": "kv-erfurt",
            "key": "mitglieder",
            "name": "Alle Mitglieder der Gliederung",
        },
        {
            "unit": "kv-jena",
            "key": "mitglieder",
            "name": "Alle Mitglieder der Gliederung",
        },
        {
            "unit": "kv-jena",
            "key": "vorstand",
            "name": "Kreisvorstand",
            "category": "Vorstand und Kommissionen",
            "roles": ["kv-jena-vorstand"],
        },
        {
            "unit": "kv-leipzig",
            "key": "mitglieder",
            "name": "Alle Mitglieder der Gliederung",
        },
    ],
    "members": [
        {
            "member_number": "1001",
            "sso_id": "sso-anna",
            "gruenes_netz_name": "anna.arndt",
            "first_name": "Anna",
            "last_name": "Arndt",
            "gender": "female",
            "email": "anna.arndt@example.org",
            "units": ["kv-erfurt", "lv-th", "bv"],
            "roles": ["bag-europa"],
        },
        {
            "member_number": "1002",
            "sso_id": "sso-ben",
            "gruenes_netz_name": "ben.berg",
            "first_name": "Ben",
            "last_name": "Berg",
            "gender": "male",
            "email": "ben.berg@example.org",
            "units": ["kv-erfurt", "lv-th", "bv"],
            "roles": [],
        },
        {
            "member_number": "1003",
            "sso_id": "sso-clara",
            "gruenes_netz_name": "clara.conrad",
            "first_name": "Clara",
            "last_name": "Conrad",
            "gender": "female",
            "email": "clara.conrad@example.org",
            "units": ["kv-leipzig", "lv-sn", "bv"],
            "roles": ["bag-europa", "bag-europa-sprecher"],
        },
        {
            "member_number": "1004",
            "sso_id": None,
            "gruenes_netz_name": None,
            "first_name": "Dana",
            "last_name": "Dorn",
            "gender": "diverse",
            "email": None,
            "units": ["kv-jena", "lv-th", "bv"],
            "roles": ["kv-jena-vorstand"],
        },
        {
            "member_number": "1005",
            "sso_id": "sso-emil",
            "gruenes_netz_name": "emil ernst",
            "first_name": "Emil",
            "last_name": "Ernst",
            "gender": "none",
            "email": "kein-gueltiger-eintrag",
            "units": ["kv-jena", "lv-th", "bv"],
            "roles": ["kv-jena-vorstand"],
        },
    ],
}

# Permission groups of the Sherpa import: unit and Sherpa group.
LV_SN = {"unit": "lv-sn", "sherpa_group": "mitglieder"}  # Clara
BAG_EUROPA = {"unit": "bv", "sherpa_group": "bag-europa"}  # Anna, Clara
KV_ERFURT = {"unit": "kv-erfurt", "sherpa_group": "mitglieder"}  # Anna, Ben
KV_JENA = {"unit": "kv-jena", "sherpa_group": "mitglieder"}  # Dana, Emil
KV_JENA_VORSTAND = {"unit": "kv-jena", "sherpa_group": "vorstand"}  # Dana, Emil


@cache
def sherpa_fixture_path() -> Path:
    directory = Path(tempfile.mkdtemp(prefix="gruene-sherpa-"))
    path = directory / "testdaten.json"
    path.write_text(json.dumps(SHERPA_FIXTURE), encoding="utf-8")
    return path


@contextmanager
def sherpa_fixture(enabled: bool = True) -> Iterator[None]:
    with mock.patch.dict(
        os.environ, {"GRUENE_SHERPA": "testdaten" if enabled else ""}
    ), mock.patch(
        "openslides_backend.services.sherpa.testdaten.TESTDATEN_PATH",
        sherpa_fixture_path(),
    ):
        yield
