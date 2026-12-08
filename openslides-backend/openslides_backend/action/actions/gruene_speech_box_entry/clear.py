"""GRUENE (Weiterentwicklungen II): Redeboxen, Redebox leeren."""

from typing import Any

from ....models.models import ListOfSpeakers
from ....permissions.permissions import Permissions
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ..speaker.gruene_speech_box import gruene_box_entries
from .delete import GrueneSpeechBoxEntryDelete


@register_action("list_of_speakers.gruene_clear_speech_box")
class ListOfSpeakersGrueneClearSpeechBox(UpdateAction):
    """
    Action to empty the speech box of a list of speakers. With quoted speech
    boxes, the next draw begins again with the box for women.
    """

    model = ListOfSpeakers()
    schema = DefaultSchema(ListOfSpeakers()).get_default_schema(
        required_properties=["id"],
        title="Empty the speech box",
        description="Removes all entries from the speech box of the list of speakers.",
    )
    permission = Permissions.ListOfSpeakers.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        entries = gruene_box_entries(self.datastore, instance["id"])
        if entries:
            self.execute_other_action(
                GrueneSpeechBoxEntryDelete,
                [{"id": entry_id} for entry_id in sorted(entries)],
            )
        instance["gruene_speech_box_women_next"] = True
        return instance
