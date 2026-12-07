"""GRUENE (Wunsch 13): KI-Schnittstelle, KI-Zugang widerrufen."""

from ....models.models import GrueneAiAccess
from ....permissions.management_levels import OrganizationManagementLevel
from ...generics.delete import DeleteAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("gruene_ai_access.delete")
class GrueneAiAccessDelete(DeleteAction):
    """
    Action to revoke an AI access. The key stops working immediately. Every
    superadmin can revoke every AI access.
    """

    model = GrueneAiAccess()
    schema = DefaultSchema(GrueneAiAccess()).get_delete_schema()
    permission = OrganizationManagementLevel.SUPERADMIN
    skip_archived_meeting_check = True
