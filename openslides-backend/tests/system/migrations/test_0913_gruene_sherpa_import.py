# GRUENE: Sherpa-Import mit Berechtigungsgruppen (Änderungswunsch Ä7)
from typing import Any
from unittest import TestCase

from psycopg.types.json import Jsonb

from openslides_backend.migrations.migration_helper import MigrationState
from openslides_backend.migrations.migrations.mig_0913_gruene_sherpa_import.migration import (
    rule_group,
)
from openslides_backend.services.postgresql.db_connection_handling import (
    get_new_os_conn,
)
from openslides_backend.shared.exceptions import BadCodingException
from tests.system.migrations.base_migration_test import BaseMigrationTestCase
from tests.system.migrations.test_0102_consultation_sequence_setting import (
    get_meeting_data,
)


def unit(*values: str) -> dict[str, Any]:
    return {"type": "unit", "values": list(values)}


def role(*values: str) -> dict[str, Any]:
    return {"type": "role", "values": list(values)}


FEMALE = {"type": "gender", "values": ["female"]}

# Conditions of old rules and the group that replaces them (None: deleted).
CASES: list[tuple[Any, tuple[str, str] | None]] = [
    # The four rules of the test VM.
    ([FEMALE, unit("lv-sn")], None),
    ([role("bag-europa")], ("bv", "bag-europa")),
    ([unit("kv-jena"), role("kv-jena-vorstand")], ("kv-jena", "vorstand")),
    ([unit("lv-th")], ("lv-th", "mitglieder")),
    # Further units and roles.
    ([unit("bv")], ("bv", "mitglieder")),
    ([unit("kv-ilm-kreis")], ("kv-ilm-kreis", "mitglieder")),
    ([unit("gj-th")], None),
    ([unit("lv-th", "kv-jena")], None),
    ([unit("lv-th"), unit("kv-jena")], None),
    ([role("bv-vorstand")], ("bv", "vorstand")),
    ([role("lv-th-vorstand"), unit("lv-th")], ("lv-th", "vorstand")),
    ([role("kv-ilm-kreis-vorstand")], ("kv-ilm-kreis", "vorstand")),
    ([role("lag-th-europa")], ("lv-th", "lag-europa")),
    (
        [role("lag-he-frieden-internationales-sprecher")],
        ("lv-he", "lag-frieden-internationales-sprecher"),
    ),
    (
        [role("bag-europa-sprecher", "bag-europa-stellv-sprecher")],
        ("bv", "bag-europa-sprecher"),
    ),
    ([role("bag-europa-sprecher")], None),
    ([role("bag-europa-stellv-sprecher")], None),
    ([role("bag-europa-sprecher", "bag-energie-stellv-sprecher")], None),
    ([role("bag-europa", "bag-energie")], None),
    ([unit("lv-th"), role("kv-jena-vorstand")], None),
    ([unit("lv-sn"), role("bag-europa")], None),
    ([role("lv-th-sprecher")], None),
    ([role("kv-jena-sprecher")], None),
    ([role("mdb")], None),
    ([role("bdk-delegiert-jena")], None),
    ([], None),
    (None, None),
    ([{"type": "role"}], None),
]


class TestRuleGroup(TestCase):
    def test_rule_group(self) -> None:
        for conditions, expected in CASES:
            self.assertEqual(rule_group(conditions), expected, conditions)


class TestMigration0913(BaseMigrationTestCase):
    migration_number = 913

    def test_0913(self) -> None:
        self.set_up_organization()
        rules = {
            f"gruene_sherpa_rule/{index}": {
                "meeting_id": 1,
                "name": f"Regel {index}",
                **({"conditions": Jsonb(conditions)} if conditions is not None else {}),
            }
            for index, (conditions, _) in enumerate(CASES, start=1)
        }
        self.create_entries(
            {**get_meeting_data(), **rules},
            {
                "nm_group_gruene_sherpa_rule_ids_gruene_sherpa_rule_t": [
                    {"group_id": 1, "gruene_sherpa_rule_id": 1},
                    {"group_id": 1, "gruene_sherpa_rule_id": 2},
                    {"group_id": 3, "gruene_sherpa_rule_id": 2},
                ]
            },
        )
        manager = self.create_migration_manager()
        result = self.make_migration_request(manager)
        if result["status"] == MigrationState.MIGRATION_FAILED:
            raise BadCodingException(
                f"Migration failed with message: {result['exception']}."
            )
        self.wait_for_migration_thread(self.MAX_WAIT)
        self.assert_migration_finalized()

        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                rows = curs.execute(
                    "SELECT * FROM gruene_sherpa_rule ORDER BY id"
                ).fetchall()
                columns = {
                    row["column_name"]
                    for row in curs.execute(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_name = 'gruene_sherpa_rule_t'"
                    ).fetchall()
                }
                links = curs.execute(
                    "SELECT group_id, gruene_sherpa_rule_id FROM "
                    "nm_group_gruene_sherpa_rule_ids_gruene_sherpa_rule_t "
                    "ORDER BY group_id, gruene_sherpa_rule_id"
                ).fetchall()
        self.assertEqual(columns, {"id", "unit", "sherpa_group", "meeting_id"})
        expected = [
            (index, target)
            for index, (_, target) in enumerate(CASES, start=1)
            if target is not None
        ]
        self.assertEqual(
            [(row["id"], (row["unit"], row["sherpa_group"])) for row in rows],
            expected,
        )
        # The view of the collection works with the new columns.
        self.assertEqual(rows[0]["id"], 2)
        self.assertEqual(rows[0]["group_ids"], [1, 3])
        self.assertNotIn("conditions", rows[0])
        # The relation of the deleted rule 1 is gone.
        self.assertEqual(
            links,
            [
                {"group_id": 1, "gruene_sherpa_rule_id": 2},
                {"group_id": 3, "gruene_sherpa_rule_id": 2},
            ],
        )
