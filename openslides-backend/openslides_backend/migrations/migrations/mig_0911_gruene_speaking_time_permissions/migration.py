from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Änderungswunsch Ä4, Rechte für individuelle Redezeiten): Adds the
    permissions list_of_speakers.gruene_can_manage_speaking_time and
    list_of_speakers.gruene_can_see_speaking_time to enum_group_permissions.

    No group gets them: list_of_speakers.can_manage includes
    gruene_can_manage_speaking_time (meta/permission.yml), so everyone who
    could set individual speaking times before still can. A data migration
    could not grant them anyway: all pending migrations run in one
    transaction, and PostgreSQL does not allow using a new enum value in the
    transaction that added it.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["group"]
