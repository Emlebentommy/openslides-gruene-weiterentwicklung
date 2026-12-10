"""GRUENE (Weiterentwicklungen III, 1): Wahlblöcke, Wahlblock anlegen."""

from typing import Any

from ....models.models import GrueneAssignmentBlock
from ....permissions.permissions import Permissions
from ...generics.create import CreateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .logic import gruene_clean_title


@register_action("gruene_assignment_block.create")
class GrueneAssignmentBlockCreate(CreateAction):
    """
    Action to create an election block. The elections are put into the block
    with gruene_assignment_block.update or assignment.update.
    """

    model = GrueneAssignmentBlock()
    schema = DefaultSchema(GrueneAssignmentBlock()).get_create_schema(
        required_properties=["title", "meeting_id"],
    )
    permission = Permissions.Assignment.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        instance["title"] = gruene_clean_title(instance["title"])
        return instance
