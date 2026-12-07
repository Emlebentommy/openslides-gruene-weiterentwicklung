from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 2, Anträge durch Gremien): Introduces the optional fields
    motion/gruene_body_name, motion/gruene_body_resolution_date and
    motion/gruene_body_contact. Existing motions keep them empty, so they stay
    motions of natural persons.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["motion"]
