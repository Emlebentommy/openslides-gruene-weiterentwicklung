"""GRUENE (Wunsch 5): Eigene Seiten, Seite anlegen."""

from typing import Any

from ....models.models import GrueneCustomPage
from ....permissions.permissions import Permissions
from ...generics.create import CreateAction
from ...mixins.weight_mixin import WeightMixin
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .content import gruene_prepare_page


@register_action("gruene_custom_page.create")
class GrueneCustomPageCreate(WeightMixin, CreateAction):
    """
    Action to create a custom page. New pages come last in the menu.
    """

    model = GrueneCustomPage()
    schema = DefaultSchema(GrueneCustomPage()).get_create_schema(
        required_properties=["title", "meeting_id"],
        optional_properties=[
            "icon",
            "published",
            "content",
            "group_ids",
            "external_url",  # GRUENE: Ä3
        ],
    )
    permission = Permissions.GrueneCustomPage.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        instance["weight"] = self.get_weight(instance["meeting_id"])
        gruene_prepare_page(self, instance, instance["meeting_id"], set())
        return instance
