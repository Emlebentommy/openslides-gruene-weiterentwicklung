"""GRUENE (Weiterentwicklungen II): Redeboxen, aus der Redebox nehmen."""

from typing import Any

from ....models.models import GrueneSpeechBoxEntry
from ....permissions.permissions import Permissions
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.delete import DeleteAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("gruene_speech_box_entry.delete")
class GrueneSpeechBoxEntryDelete(DeleteAction):
    """
    Action to leave the speech box. Everybody can take themselves out, those
    with list_of_speakers.can_manage everybody.
    """

    model = GrueneSpeechBoxEntry()
    schema = DefaultSchema(GrueneSpeechBoxEntry()).get_delete_schema()
    permission = Permissions.ListOfSpeakers.CAN_MANAGE

    def check_permissions(self, instance: dict[str, Any]) -> None:
        entry = self.datastore.get(
            fqid_from_collection_and_id(self.model.collection, instance["id"]),
            ["meeting_user_id"],
            lock_result=False,
        )
        if entry.get("meeting_user_id"):
            meeting_user = self.datastore.get(
                fqid_from_collection_and_id("meeting_user", entry["meeting_user_id"]),
                ["user_id"],
                lock_result=False,
            )
            if meeting_user.get("user_id") == self.user_id:
                return
        super().check_permissions(instance)
