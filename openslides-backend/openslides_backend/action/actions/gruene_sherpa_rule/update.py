"""GRUENE (Wunsch 3): Teilnehmende über Sherpa-Regeln, Regel ändern."""

from typing import Any

from ....models.models import GrueneSherpaRule
from ....permissions.permissions import Permissions
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .conditions import (
    gruene_check_conditions,
    gruene_check_rule_groups,
    gruene_require_sherpa,
    gruene_sherpa_conditions_schema,
    gruene_sherpa_group_ids_schema,
)


@register_action("gruene_sherpa_rule.update")
class GrueneSherpaRuleUpdate(UpdateAction):
    """
    Action to update a Sherpa rule. The participants change with the next
    synchronization (meeting.gruene_sherpa_sync).
    """

    model = GrueneSherpaRule()
    schema = DefaultSchema(GrueneSherpaRule()).get_update_schema(
        optional_properties=["name"],
        additional_optional_fields={
            "conditions": gruene_sherpa_conditions_schema,
            "group_ids": gruene_sherpa_group_ids_schema,
        },
    )
    permission = Permissions.User.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        if "conditions" in instance:
            instance["conditions"] = gruene_check_conditions(
                gruene_require_sherpa(), instance["conditions"]
            )
        if "group_ids" in instance:
            rule = self.datastore.get(
                fqid_from_collection_and_id("gruene_sherpa_rule", instance["id"]),
                ["meeting_id"],
                lock_result=False,
            )
            gruene_check_rule_groups(
                self.datastore, rule["meeting_id"], instance["group_ids"]
            )
        return instance
