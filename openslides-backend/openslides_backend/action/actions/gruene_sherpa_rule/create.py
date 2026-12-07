"""GRUENE (Wunsch 3): Teilnehmende über Sherpa-Regeln, Regel anlegen."""

from typing import Any

from ....models.models import GrueneSherpaRule
from ....permissions.permissions import Permissions
from ....shared.exceptions import ActionException
from ....shared.filters import FilterOperator
from ...generics.create import CreateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .conditions import (
    GRUENE_SHERPA_MAX_RULES,
    gruene_check_conditions,
    gruene_check_rule_groups,
    gruene_require_sherpa,
    gruene_sherpa_conditions_schema,
    gruene_sherpa_group_ids_schema,
)


@register_action("gruene_sherpa_rule.create")
class GrueneSherpaRuleCreate(CreateAction):
    """
    Action to create a Sherpa rule. The participants change with the next
    synchronization (meeting.gruene_sherpa_sync).
    """

    model = GrueneSherpaRule()
    schema = DefaultSchema(GrueneSherpaRule()).get_create_schema(
        required_properties=["meeting_id"],
        optional_properties=["name"],
        additional_required_fields={
            "conditions": gruene_sherpa_conditions_schema,
            "group_ids": gruene_sherpa_group_ids_schema,
        },
    )
    permission = Permissions.User.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        adapter = gruene_require_sherpa()
        meeting_id = instance["meeting_id"]
        if (
            self.datastore.count(
                "gruene_sherpa_rule", FilterOperator("meeting_id", "=", meeting_id)
            )
            >= GRUENE_SHERPA_MAX_RULES
        ):
            raise ActionException(
                "A meeting can have at most {{max}} Sherpa rules.",
                message_args={"max": GRUENE_SHERPA_MAX_RULES},
            )
        instance["conditions"] = gruene_check_conditions(
            adapter, instance["conditions"]
        )
        gruene_check_rule_groups(self.datastore, meeting_id, instance["group_ids"])
        return instance
