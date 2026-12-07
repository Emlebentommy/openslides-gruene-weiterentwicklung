from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 7, Interaktiver Projektor): Introduces the settings
    projector/gruene_interactive and projector/gruene_interactive_reset. Both
    are off for existing projectors.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["projector"]
