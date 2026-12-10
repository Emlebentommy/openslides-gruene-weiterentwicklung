"""GRUENE (Weiterentwicklungen III, 1): Wahlblöcke an der Wahl.

Eine Wahl, die über assignment.create oder assignment.update ohne Position in
einen Wahlblock kommt, geht an dessen Ende. Siehe auch
gruene_assignment_block/logic.py.
"""

from typing import Any

from ....services.database.commands import GetManyRequest
from ....shared.patterns import fqid_from_collection_and_id
from ...action import Action


class GrueneAssignmentBlockMixin(Action):
    """
    For assignment.create and assignment.update: an election that comes into
    an election block goes to its end.
    """

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        gruene_set_block_weight(self, instance)
        return instance


def gruene_set_block_weight(action: Action, instance: dict[str, Any]) -> None:
    """
    For assignment.create and assignment.update: an election that comes into
    a block without a position goes to the end of the block. Without block,
    the position is removed.
    """
    if (
        "gruene_assignment_block_id" not in instance
        or "gruene_assignment_block_weight" in instance
    ):
        return
    block_id = instance["gruene_assignment_block_id"]
    if not block_id:
        instance["gruene_assignment_block_weight"] = None
        return
    if not instance.get("meta_new"):
        current = action.datastore.get(
            fqid_from_collection_and_id("assignment", instance["id"]),
            ["gruene_assignment_block_id"],
            lock_result=False,
        )
        if current.get("gruene_assignment_block_id") == block_id:
            return
    block = action.datastore.get(
        fqid_from_collection_and_id("gruene_assignment_block", block_id),
        ["assignment_ids"],
    )
    weights = [
        assignment.get("gruene_assignment_block_weight") or 0
        for assignment in action.datastore.get_many(
            [
                GetManyRequest(
                    "assignment",
                    block.get("assignment_ids") or [],
                    ["gruene_assignment_block_weight"],
                )
            ]
        )
        .get("assignment", {})
        .values()
    ]
    instance["gruene_assignment_block_weight"] = max(weights, default=0) + 1
