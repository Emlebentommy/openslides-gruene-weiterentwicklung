from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Fehlerbehebung Redelisten-Countdown): Introduces the optional field
    projector_countdown/gruene_normal_default_time. It keeps the regular speaking
    time while an intervention or an interposed question temporarily changes the
    default_time of the list of speakers countdown. Existing countdowns keep it
    empty.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["projector_countdown"]
