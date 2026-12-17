"""GRUENE (Weiterentwicklungen III, 1): Wahlblöcke, Wahlblock ändern."""

from typing import Any

from ....models.models import GrueneAssignmentBlock
from ....permissions.permissions import Permissions
from ....services.database.commands import GetManyRequest
from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ..assignment.create_update_delete import AssignmentActionSet
from .logic import gruene_clean_title


@register_action("gruene_assignment_block.update")
class GrueneAssignmentBlockUpdate(UpdateAction):
    """
    Action to update an election block. assignment_ids are the elections of
    the block in their order: elections that are not in the list leave the
    block, elections of another block move into this one. The order is
    stored in assignment/gruene_assignment_block_weight.
    """

    model = GrueneAssignmentBlock()
    schema = DefaultSchema(GrueneAssignmentBlock()).get_update_schema(
        optional_properties=["title", "assignment_ids"],
    )
    permission = Permissions.Assignment.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        if "title" in instance:
            instance["title"] = gruene_clean_title(instance["title"])
        if "assignment_ids" in instance:
            self.gruene_set_assignments(
                instance["id"], instance.pop("assignment_ids") or []
            )
        return instance

    def gruene_set_assignments(self, block_id: int, assignment_ids: list[int]) -> None:
        if len(set(assignment_ids)) != len(assignment_ids):
            raise ActionException("An election can only be in a block once.")
        block = self.datastore.get(
            fqid_from_collection_and_id(self.model.collection, block_id),
            ["meeting_id", "assignment_ids"],
        )
        current_ids = set(block.get("assignment_ids") or [])
        assignments = self.datastore.get_many(
            [
                GetManyRequest(
                    "assignment",
                    sorted(current_ids | set(assignment_ids)),
                    [
                        "meeting_id",
                        "gruene_assignment_block_id",
                        "gruene_assignment_block_weight",
                    ],
                )
            ]
        ).get("assignment", {})
        for assignment_id in assignment_ids:
            assignment = assignments.get(assignment_id)
            if not assignment or assignment.get("meeting_id") != block["meeting_id"]:
                raise ActionException(
                    "The election {{id}} does not belong to the meeting of the block.",
                    message_args={"id": assignment_id},
                )
        payloads: list[dict[str, Any]] = [
            {
                "id": assignment_id,
                "gruene_assignment_block_id": None,
                "gruene_assignment_block_weight": None,
            }
            for assignment_id in sorted(current_ids - set(assignment_ids))
        ]
        for weight, assignment_id in enumerate(assignment_ids, start=1):
            assignment = assignments[assignment_id]
            if (
                assignment.get("gruene_assignment_block_id") != block_id
                or assignment.get("gruene_assignment_block_weight") != weight
            ):
                payloads.append(
                    {
                        "id": assignment_id,
                        "gruene_assignment_block_id": block_id,
                        "gruene_assignment_block_weight": weight,
                    }
                )
        if payloads:
            self.execute_other_action(
                AssignmentActionSet.get_action("update"), payloads
            )
