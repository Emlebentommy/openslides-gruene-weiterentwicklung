"""GRUENE (Weiterentwicklungen III, 1): Wahlblöcke, Wahlblock löschen."""

from ....models.models import GrueneAssignmentBlock
from ....permissions.permissions import Permissions
from ...generics.delete import DeleteAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("gruene_assignment_block.delete")
class GrueneAssignmentBlockDelete(DeleteAction):
    """
    Action to delete an election block. The elections stay, without block.
    """

    model = GrueneAssignmentBlock()
    schema = DefaultSchema(GrueneAssignmentBlock()).get_delete_schema()
    permission = Permissions.Assignment.CAN_MANAGE
