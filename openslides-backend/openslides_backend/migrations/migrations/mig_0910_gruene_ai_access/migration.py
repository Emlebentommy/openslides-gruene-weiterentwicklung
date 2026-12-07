from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 13, KI-Schnittstelle): Introduces the collection
    gruene_ai_access with its relation organization/gruene_ai_access_ids and
    the setting organization/gruene_ai_enabled. The AI interface is off and
    there are no AI accesses after the migration.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["organization"]
