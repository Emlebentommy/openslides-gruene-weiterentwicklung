from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 5, Eigene Seiten): Introduces the collection
    gruene_custom_page with its relations meeting/gruene_custom_page_ids,
    group/gruene_custom_page_ids and meeting_mediafile/gruene_custom_page_ids,
    and the permission gruene_custom_page.can_manage. No group gets the
    permission; admins have it anyway. Existing meetings have no pages.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["meeting", "group", "meeting_mediafile"]
