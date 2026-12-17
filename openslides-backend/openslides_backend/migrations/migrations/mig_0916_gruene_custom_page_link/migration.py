from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Weiterentwicklungen II, Ä3): Introduces
    gruene_custom_page/external_url. A custom page with an address is a link:
    its menu entry opens the address in a new tab. Existing pages have no
    address and stay pages with content.
    """

    ORIGIN_COLLECTIONS = ["gruene_custom_page"]
