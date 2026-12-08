"""GRUENE (Wunsch 3, Änderungswunsch Ä7): Sherpa-Import, Berechtigungsgruppe
ändern."""

from typing import Any

from ....models.models import GrueneSherpaRule
from ....permissions.permissions import Permissions
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .checks import (
    gruene_check_rule_groups,
    gruene_check_sherpa_group,
    gruene_require_sherpa,
    gruene_sherpa_group_ids_schema,
    gruene_sherpa_key_schema,
)


@register_action("gruene_sherpa_rule.update")
class GrueneSherpaRuleUpdate(UpdateAction):
    """
    Action to update a permission group of the Sherpa import. The
    participants change with the next synchronization
    (meeting.gruene_sherpa_sync).
    """

    model = GrueneSherpaRule()
    schema = DefaultSchema(GrueneSherpaRule()).get_update_schema(
        additional_optional_fields={
            "unit": gruene_sherpa_key_schema,
            "sherpa_group": gruene_sherpa_key_schema,
            "group_ids": gruene_sherpa_group_ids_schema,
        },
    )
    permission = Permissions.User.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        rule = self.datastore.get(
            fqid_from_collection_and_id("gruene_sherpa_rule", instance["id"]),
            ["meeting_id", "unit", "sherpa_group"],
            lock_result=False,
        )
        if "unit" in instance or "sherpa_group" in instance:
            # Unit and group are checked together: a group key only exists
            # within its unit.
            unit: str = instance.get("unit") or rule.get("unit") or ""
            group: str = instance.get("sherpa_group") or rule.get("sherpa_group") or ""
            gruene_check_sherpa_group(gruene_require_sherpa(), unit, group)
        if "group_ids" in instance:
            gruene_check_rule_groups(
                self.datastore, rule["meeting_id"], instance["group_ids"]
            )
        return instance
