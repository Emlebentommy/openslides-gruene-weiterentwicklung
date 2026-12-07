from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 10): Introduces the optional field speaker/gruene_speaking_time,
    an individual speaking time in seconds. Existing speakers keep it empty and
    therefore use the default countdown time as before.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["speaker"]
