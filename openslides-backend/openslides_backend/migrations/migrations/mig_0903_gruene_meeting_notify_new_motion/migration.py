from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 9, E-Mail bei neuen Anträgen): Introduces the setting
    meeting/gruene_notify_admins_new_motion. It is off in existing meetings.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["meeting"]
