"""GRUENE (Weiterentwicklungen II): Redeboxen, aus der Redebox ziehen.

Die Ziehung selbst steht in logic.py. Die Gezogenen kommen über speaker.create
ans Ende der Redeliste; speaker.create nimmt sie dabei aus der Redebox
(speaker/gruene_speech_box.py).
"""

from typing import Any

from ....models.models import ListOfSpeakers
from ....permissions.permissions import Permissions
from ....services.database.commands import GetManyRequest
from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ...util.typing import ActionData, ActionResultElement
from ..speaker.create import SpeakerCreateAction
from ..speaker.gruene_speech_box import (
    gruene_box_entries,
    gruene_waiting_meeting_user_ids,
)
from .logic import GrueneBoxEntry, gruene_draw

GRUENE_MAX_DRAW = 1000


@register_action("list_of_speakers.gruene_draw_speech_box")
class ListOfSpeakersGrueneDrawSpeechBox(UpdateAction):
    """
    Action to draw participants at random from the speech box of a list of
    speakers. They go to the end of the list of speakers in the order of the
    draw, the others stay in the box. Participants who cannot be on the list
    of speakers now (not present although only present users may speak, or
    already waiting on the list) are not drawn and stay in the box.
    """

    model = ListOfSpeakers()
    schema = DefaultSchema(ListOfSpeakers()).get_default_schema(
        required_properties=["id"],
        additional_required_fields={
            "count": {"type": "integer", "minimum": 1, "maximum": GRUENE_MAX_DRAW}
        },
        title="Draw from the speech box",
        description="Draws participants at random from the speech box and puts them on the list of speakers.",
    )
    permission = Permissions.ListOfSpeakers.CAN_MANAGE

    def prepare_action_data(self, action_data: ActionData) -> ActionData:
        self.gruene_drawn: dict[int, list[int]] = {}
        return super().prepare_action_data(action_data)

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        list_of_speakers_id = instance["id"]
        count = instance.pop("count")
        list_of_speakers = self.datastore.get(
            fqid_from_collection_and_id("list_of_speakers", list_of_speakers_id),
            ["meeting_id", "gruene_speech_box_women_next"],
        )
        meeting_id = list_of_speakers["meeting_id"]
        meeting = self.datastore.get(
            fqid_from_collection_and_id("meeting", meeting_id),
            [
                "gruene_speech_box_quoted",
                "list_of_speakers_present_users_only",
                "list_of_speakers_allow_multiple_speakers",
                "present_user_ids",
            ],
        )
        entries = gruene_box_entries(self.datastore, list_of_speakers_id)
        if not entries:
            raise ActionException("The speech box is empty.")
        candidates = self.gruene_candidates(
            list(entries.values()), list_of_speakers_id, meeting
        )
        if not candidates:
            raise ActionException(
                "Nobody in the speech box can be put on the list of speakers now."
            )
        women_next = list_of_speakers.get("gruene_speech_box_women_next")
        draw = gruene_draw(
            candidates,
            count,
            bool(meeting.get("gruene_speech_box_quoted")),
            women_next is not False,
        )
        for entry in draw.entries:
            # One call per speaker: speaker.create only takes one, and each
            # new speaker goes to the end of the list.
            self.execute_other_action(
                SpeakerCreateAction,
                [
                    {
                        "list_of_speakers_id": list_of_speakers_id,
                        "meeting_user_id": entry.meeting_user_id,
                    }
                ],
            )
        self.gruene_drawn[list_of_speakers_id] = [
            entry.meeting_user_id for entry in draw.entries
        ]
        instance["gruene_speech_box_women_next"] = draw.women_next
        return instance

    def gruene_candidates(
        self,
        entries: list[dict[str, Any]],
        list_of_speakers_id: int,
        meeting: dict[str, Any],
    ) -> list[GrueneBoxEntry]:
        excluded: set[int] = set()
        if not meeting.get("list_of_speakers_allow_multiple_speakers"):
            excluded = gruene_waiting_meeting_user_ids(
                self.datastore, list_of_speakers_id
            )
        present: set[int] | None = None
        if meeting.get("list_of_speakers_present_users_only"):
            present_users = set(meeting.get("present_user_ids") or [])
            meeting_users = self.datastore.get_many(
                [
                    GetManyRequest(
                        "meeting_user",
                        [entry["meeting_user_id"] for entry in entries],
                        ["user_id"],
                    )
                ],
                lock_result=False,
            ).get("meeting_user", {})
            present = {
                meeting_user_id
                for meeting_user_id, meeting_user in meeting_users.items()
                if meeting_user.get("user_id") in present_users
            }
        return [
            GrueneBoxEntry(
                entry["id"], entry.get("box") or "", entry["meeting_user_id"]
            )
            for entry in sorted(entries, key=lambda entry: entry["id"])
            if entry["meeting_user_id"] not in excluded
            and (present is None or entry["meeting_user_id"] in present)
        ]

    def create_action_result_element(
        self, instance: dict[str, Any]
    ) -> ActionResultElement | None:
        return {
            "id": instance["id"],
            "drawn_meeting_user_ids": self.gruene_drawn.get(instance["id"], []),
        }
