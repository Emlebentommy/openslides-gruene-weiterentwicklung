"""GRUENE (Weiterentwicklungen II): Redeboxen, der Teil für speaker.create.

Ist die Redebox einer Veranstaltung eingeschaltet
(meeting/gruene_speech_box_enabled), setzen sich Teilnehmende nicht mehr selbst
mit einem normalen Redebeitrag auf die Redeliste, sondern gehen in die Redebox
(Sammlung gruene_speech_box_entry, Aktionen in
actions/gruene_speech_box_entry/). Geschäftsordnungsanträge, Zwischenfragen
und Kurzinterventionen gehen wie bisher direkt. Wer Redelisten verwalten darf,
setzt Personen weiter direkt auf die Redeliste.

Wer regulär auf die Redeliste kommt, durch die Ziehung oder direkt durch die
Redeleitung, verlässt die Redebox dieser Redeliste.

Dieses Modul liegt im Paket speaker und importiert die Aktionen der Redebox
erst beim Aufruf, weil die Ziehung ihrerseits speaker.create aufruft.
"""

from typing import Any

from ....permissions.permission_helper import has_perm
from ....permissions.permissions import Permissions
from ....services.database.interface import Database
from ....shared.exceptions import ActionException
from ....shared.filters import And, FilterOperator, Or
from ....shared.patterns import fqid_from_collection_and_id
from ...action import Action
from .speech_state import SpeechState

GRUENE_BOX_OPEN = "open"
GRUENE_BOX_WOMEN = "women"
GRUENE_FEMALE_GENDER_NAME = "female"


def gruene_is_normal_speech(instance: dict[str, Any]) -> bool:
    """
    A speech for which one has to go through the speech box: not a point of
    order, an interposed question, an intervention or an answer.
    """
    return (
        not instance.get("point_of_order")
        and instance.get("speech_state")
        not in (SpeechState.INTERPOSED_QUESTION, SpeechState.INTERVENTION)
        and not instance.get("answer_to_id")
        and not instance.get("answer")
    )


def gruene_is_female(datastore: Database, user_id: int) -> bool:
    user = datastore.get(
        fqid_from_collection_and_id("user", user_id), ["gender_id"], lock_result=False
    )
    if not (gender_id := user.get("gender_id")):
        return False
    gender = datastore.get(
        fqid_from_collection_and_id("gender", gender_id), ["name"], lock_result=False
    )
    return gender.get("name") == GRUENE_FEMALE_GENDER_NAME


def gruene_box_entries(
    datastore: Database,
    list_of_speakers_id: int,
    meeting_user_id: int | None = None,
    lock_result: bool = False,
) -> dict[int, dict[str, Any]]:
    """
    The entries of a speech box, optionally only those of one participant.
    filter() also knows the entries created and deleted earlier in the same
    request, unlike list_of_speakers/gruene_speech_box_entry_ids.
    """
    filters = [FilterOperator("list_of_speakers_id", "=", list_of_speakers_id)]
    if meeting_user_id:
        filters.append(FilterOperator("meeting_user_id", "=", meeting_user_id))
    return datastore.filter(
        "gruene_speech_box_entry",
        And(*filters),
        ["id", "box", "meeting_user_id", "created"],
        lock_result=lock_result,
    )


def gruene_waiting_meeting_user_ids(
    datastore: Database, list_of_speakers_id: int
) -> set[int]:
    """The participants who wait on the list of speakers with a normal speech."""
    speakers = datastore.filter(
        "speaker",
        And(
            FilterOperator("list_of_speakers_id", "=", list_of_speakers_id),
            FilterOperator("begin_time", "=", None),
            Or(
                FilterOperator("point_of_order", "=", False),
                FilterOperator("point_of_order", "=", None),
            ),
        ),
        ["meeting_user_id", "speech_state", "answer"],
        lock_result=False,
    )
    return {
        speaker["meeting_user_id"]
        for speaker in speakers.values()
        if speaker.get("meeting_user_id") and gruene_is_normal_speech(speaker)
    }


def gruene_check_speech_box(
    action: Action,
    instance: dict[str, Any],
    meeting: dict[str, Any],
    user_id: int | None,
    meeting_id: int,
) -> None:
    """
    speaker.create: With the speech box switched on, participants cannot put
    themselves on the list of speakers with a normal speech. meeting must
    contain gruene_speech_box_enabled.
    """
    if (
        meeting.get("gruene_speech_box_enabled")
        and not action.internal
        and user_id == action.user_id
        and gruene_is_normal_speech(instance)
        and not has_perm(
            action.datastore,
            action.user_id,
            Permissions.ListOfSpeakers.CAN_MANAGE,
            meeting_id,
        )
    ):
        raise ActionException(
            "To get on the list of speakers, please go into the speech box."
        )


def gruene_leave_speech_box(action: Action, instance: dict[str, Any]) -> None:
    """
    speaker.create: Whoever gets on the list of speakers with a normal speech
    leaves the speech box of this list.
    """
    meeting_user_id = instance.get("meeting_user_id")
    if not meeting_user_id or not gruene_is_normal_speech(instance):
        return
    entries = gruene_box_entries(
        action.datastore, instance["list_of_speakers_id"], meeting_user_id
    )
    if entries:
        # Import here: the actions of the speech box import speaker.create.
        from ..gruene_speech_box_entry.delete import GrueneSpeechBoxEntryDelete

        action.execute_other_action(
            GrueneSpeechBoxEntryDelete, [{"id": entry_id} for entry_id in entries]
        )
