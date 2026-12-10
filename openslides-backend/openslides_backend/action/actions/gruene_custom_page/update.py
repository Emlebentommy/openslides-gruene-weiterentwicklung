"""GRUENE (Wunsch 5): Eigene Seiten, Seite ändern."""

from typing import Any

from ....models.models import GrueneCustomPage
from ....permissions.permissions import Permissions
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .content import gruene_prepare_page


@register_action("gruene_custom_page.update")
class GrueneCustomPageUpdate(UpdateAction):
    """
    Action to update a custom page.
    """

    model = GrueneCustomPage()
    schema = DefaultSchema(GrueneCustomPage()).get_update_schema(
        optional_properties=[
            "title",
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
        page = self.datastore.get(
            fqid_from_collection_and_id(self.model.collection, instance["id"]),
            ["meeting_id", "meeting_mediafile_ids"],
            lock_result=False,
        )
        gruene_prepare_page(
            self,
            instance,
            page["meeting_id"],
            set(page.get("meeting_mediafile_ids") or []),
        )
        return instance
