from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Änderungswunsch Ä6, E-Mails über neue Anträge und Bewerbungen per
    Recht): Adds the permissions motion.gruene_can_receive_notifications and
    assignment.gruene_can_receive_notifications to enum_group_permissions.

    No group gets them, so the admin group stays the only recipient of the
    notifications until someone grants the permissions.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["group"]
