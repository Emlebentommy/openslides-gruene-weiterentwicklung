"""GRUENE (Wunsch 5): Eigene Seiten, Seite löschen."""

from ....models.models import GrueneCustomPage
from ....permissions.permissions import Permissions
from ...generics.delete import DeleteAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("gruene_custom_page.delete")
class GrueneCustomPageDelete(DeleteAction):
    """
    Action to delete a custom page. The files stay in the file manager.
    """

    model = GrueneCustomPage()
    schema = DefaultSchema(GrueneCustomPage()).get_delete_schema()
    permission = Permissions.GrueneCustomPage.CAN_MANAGE
