"""
GRUENE: Spätere OpenSlides-Migrationen laufen trotz unserer Nummern 0900–0999
(Korrektur in create_schema.py und migration_handler.py).

Unsere Migrationen liegen über denen von OpenSlides (0100–0103). Eine spätere
OpenSlides-Migration, hier als 0104 nachgestellt, liegt also unter der
höchsten Nummer in der Tabelle version und muss trotzdem laufen: nach einer
Neuinstallation ebenso wie auf einer Instanz, die unsere Migrationen einzeln
ausgeführt hat. Außerdem prüfen die Tests den Reparaturbefehl für Instanzen,
die vor der Korrektur neu eingerichtet wurden.
"""

from typing import Any
from unittest import TestCase
from unittest.mock import Mock, patch

from psycopg import Cursor
from psycopg.rows import DictRow

from openslides_backend.migrations.base import BaseMigration
from openslides_backend.migrations.migration_helper import (
    MigrationHelper,
    MigrationState,
)
from openslides_backend.migrations.migration_manager import MigrationManager
from openslides_backend.services.postgresql.create_schema import fill_empty_version
from openslides_backend.services.postgresql.db_connection_handling import (
    get_new_os_conn,
)
from tests.system.migrations.base_migration_test import BaseMigrationTestCase

UPSTREAM_INDEX = 104
UPSTREAM_PACKAGE = "mig_0104_upstream_test"

# The repair from gruene/docs/05-eigene-funktionen.md ("Bestehende Instanzen")
# for instances installed fresh before the correction. Only these have a row
# 899, and the unfixed fill_empty_version left replace_tables empty.
REPAIR_SQL = """
DELETE FROM version
 WHERE migration_index BETWEEN 104 AND 899
   AND migration_state = 'finalized'
   AND replace_tables IS NULL
   AND EXISTS (SELECT 1 FROM version WHERE migration_index = 899)
"""


class UpstreamMigration(BaseMigration):
    """Stands in for a later upstream migration 0104 without a folder."""

    ORIGIN_COLLECTIONS: list[str] = []
    executed = 0

    @staticmethod
    def data_manipulation(curs: Cursor[DictRow], stash: dict[str, Any] | None) -> None:
        UpstreamMigration.executed += 1


def get_version_states() -> dict[int, str]:
    with get_new_os_conn() as conn:
        with conn.cursor() as curs:
            rows = curs.execute(
                "SELECT migration_index, migration_state FROM version;"
            ).fetchall()
    return {row["migration_index"]: row["migration_state"] for row in rows}


class TestGrueneUpstreamMigrations(TestCase):
    def setUp(self) -> None:
        # Leere Datenbank, eingerichtet wie bei einer Neuinstallation.
        BaseMigrationTestCase.apply_fresh_relational_schema()
        UpstreamMigration.executed = 0
        self.addCleanup(BaseMigrationTestCase.apply_fresh_relational_schema)
        self.addCleanup(MigrationHelper.load_migrations)

    def cleanup_migrate_thread(self) -> None:
        if thread := MigrationHelper.migrate_thread:
            thread.join(15)
            MigrationHelper.migrate_thread = None
        MigrationHelper.migrate_thread_exception = None
        if MigrationHelper.migrate_thread_stream:
            MigrationHelper.migrate_thread_stream_can_be_closed = True
            MigrationHelper.close_migrate_thread_stream()

    def existing_migrations(self) -> set[int]:
        MigrationHelper.load_migrations()
        return set(MigrationHelper.migrations)

    def add_upstream_migration(self) -> None:
        """
        Simulates an upstream release that brings migration 0104: The backend
        knows one migration more than the folders in this repo.
        """
        load_migrations = MigrationHelper.load_migrations
        get_migration_class = MigrationHelper.get_migration_class

        def load_migrations_with_upstream() -> None:
            load_migrations()
            MigrationHelper.migrations[UPSTREAM_INDEX] = UPSTREAM_PACKAGE
            MigrationHelper.migrations = dict(
                sorted(MigrationHelper.migrations.items())
            )

        def get_migration_class_with_upstream(package_name: str) -> Any:
            if package_name == UPSTREAM_PACKAGE:
                return UpstreamMigration
            return get_migration_class(package_name)

        for name, replacement in (
            ("load_migrations", load_migrations_with_upstream),
            ("get_migration_class", get_migration_class_with_upstream),
        ):
            patcher = patch.object(MigrationHelper, name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)

    def migrate(self) -> None:
        # Registered after the patches, so it runs before they are stopped.
        self.addCleanup(self.cleanup_migrate_thread)
        manager = MigrationManager(Mock(), Mock(), Mock())
        manager.handle_request({"cmd": "migrate", "verbose": True})
        assert (thread := MigrationHelper.migrate_thread)
        thread.join(15)
        assert not thread.is_alive(), "Migration did not finish in time."

    def write_unfixed_fresh_install(self) -> None:
        """The table version as the unfixed fill_empty_version left it."""
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                curs.execute("DELETE FROM version;")
                curs.execute(
                    "INSERT INTO version (migration_index, migration_state) "
                    "SELECT generate_series(100, %s), %s;",
                    (
                        MigrationHelper.get_backend_migration_index(),
                        MigrationState.FINALIZED,
                    ),
                )
            conn.commit()

    def repair(self) -> None:
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                curs.execute(REPAIR_SQL)
            conn.commit()

    def assert_upstream_migration_runs(self) -> None:
        self.migrate()
        states = get_version_states()
        self.assertEqual(
            states.get(UPSTREAM_INDEX),
            MigrationState.FINALIZED,
            f"Migration {UPSTREAM_INDEX} did not run, exception: "
            f"{MigrationHelper.migrate_thread_exception!r}",
        )
        self.assertEqual(
            UpstreamMigration.executed,
            1,
            f"Migration {UPSTREAM_INDEX} was not executed exactly once.",
        )
        self.assertIsNone(MigrationHelper.migrate_thread_exception)
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                MigrationHelper.assert_migration_index(curs)
                self.assertEqual(
                    MigrationHelper.get_migration_state(curs), MigrationState.FINALIZED
                )

    def test_fill_empty_version_only_existing_migrations(self) -> None:
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                curs.execute("DELETE FROM version;")
                conn.commit()
                fill_empty_version(curs, MigrationHelper.get_backend_migration_index())
        states = get_version_states()
        self.assertNotIn(UPSTREAM_INDEX, states)
        self.assertEqual(set(states), self.existing_migrations())
        self.assertEqual(set(states.values()), {MigrationState.FINALIZED})

    def test_fresh_install(self) -> None:
        states = get_version_states()
        self.assertEqual(set(states), self.existing_migrations())
        self.assertNotIn(UPSTREAM_INDEX, states)
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                self.assertEqual(
                    MigrationHelper.get_database_migration_index(curs),
                    MigrationHelper.get_backend_migration_index(),
                )
                MigrationHelper.assert_migration_index(curs)
                MigrationHelper.assert_finalized(curs)

    def test_later_upstream_migration_after_fresh_install(self) -> None:
        self.add_upstream_migration()
        self.assert_upstream_migration_runs()

    def test_later_upstream_migration_after_single_migrations(self) -> None:
        """
        Like the instance on the VM: it ran 0100–0103 and our 09xx one by one,
        so the table version holds exactly these numbers.
        """
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                curs.execute("DELETE FROM version;")
                for index in self.existing_migrations():
                    MigrationHelper.set_database_migration_info(
                        curs, index, MigrationState.FINALIZED, {}
                    )
        self.add_upstream_migration()
        self.assert_upstream_migration_runs()

    def test_repair_unfixed_fresh_install(self) -> None:
        self.write_unfixed_fresh_install()
        self.repair()
        self.assertEqual(set(get_version_states()), self.existing_migrations())
        self.add_upstream_migration()
        self.assert_upstream_migration_runs()

    def test_repair_unfixed_fresh_install_after_upstream_update(self) -> None:
        """The update with 0104 came before the repair: 0104 still runs."""
        self.write_unfixed_fresh_install()
        self.add_upstream_migration()
        self.repair()
        self.assertEqual(
            set(get_version_states()), self.existing_migrations() - {UPSTREAM_INDEX}
        )
        self.assert_upstream_migration_runs()

    def test_repair_keeps_unaffected_instances(self) -> None:
        # Fresh install with the correction.
        states = get_version_states()
        self.repair()
        self.assertEqual(get_version_states(), states)
        # Fresh install after an update with 0104: its row is no leftover.
        self.add_upstream_migration()
        BaseMigrationTestCase.apply_fresh_relational_schema()
        states = get_version_states()
        self.assertEqual(states.get(UPSTREAM_INDEX), MigrationState.FINALIZED)
        self.repair()
        self.assertEqual(get_version_states(), states)
