from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 6, Gremienadmins aus Sherpa-Rollen): Introduces the fields
    committee/gruene_sherpa_manager_roles, committee/gruene_sherpa_manager_ids
    and committee/gruene_sherpa_synced_at. Existing committees have no roles.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["committee"]
