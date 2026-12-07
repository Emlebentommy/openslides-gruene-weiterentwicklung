"""
GRUENE (Wunsch 10): Individuelle Redezeit pro Redner*in.

Admins legen in der Redeliste für einzelne Personen eine eigene Redezeit fest
(Feld speaker/gruene_speaking_time, in Sekunden). Wird die Person aufgerufen
(speaker.speak), startet der mit der Redeliste gekoppelte Countdown mit dieser
Zeit statt mit der Standardzeit.

Die Standardzeit des Countdowns (default_time) bleibt dabei unverändert. Sonst
bekämen nach einer Person mit 10 Minuten auch alle folgenden 10 Minuten, denn
speaker.end_speech setzt den Countdown auf default_time zurück.

Redet die Person nach einer Pause oder Zwischenfrage weiter (speaker.unpause),
läuft der Countdown mit ihrer Restzeit weiter. Die Restzeit wird aus Beginn,
Pausen und eigener Redezeit berechnet, weil eine Zwischenfrage den Countdown
für die fragende Person neu startet.
"""

from datetime import datetime
from time import time
from typing import Any
from zoneinfo import ZoneInfo

from ....models.models import Speaker
from ....permissions.permissions import Permissions
from ....shared.filters import And, FilterOperator
from ....shared.patterns import fqid_from_collection_and_id
from ...action import Action
from ...generics.update import UpdateAction
from ...mixins.singular_action_mixin import SingularActionMixin
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ..projector_countdown.update import ProjectorCountdownUpdate


def _coupled_los_countdown(action: Action, meeting_id: int) -> dict[str, Any] | None:
    """Returns the countdown coupled to the list of speakers, if there is one."""
    meeting = action.datastore.get(
        fqid_from_collection_and_id("meeting", meeting_id),
        ["list_of_speakers_couple_countdown", "list_of_speakers_countdown_id"],
    )
    countdown_id = meeting.get("list_of_speakers_countdown_id")
    if not meeting.get("list_of_speakers_couple_countdown") or not countdown_id:
        return None
    return action.datastore.get(
        fqid_from_collection_and_id("projector_countdown", countdown_id),
        ["id", "default_time"],
    )


def gruene_start_los_countdown(action: Action, meeting_id: int, seconds: int) -> None:
    """
    Starts the coupled countdown with an individual speaking time.
    In contrast to CountdownControl.control_los_countdown the countdown's
    default_time is not changed.
    """
    if countdown := _coupled_los_countdown(action, meeting_id):
        action.execute_other_action(
            ProjectorCountdownUpdate,
            [
                {
                    "id": countdown["id"],
                    "running": True,
                    "countdown_time": round(time()) + seconds,
                }
            ],
        )


def gruene_continue_los_countdown(
    action: Action, speaker: dict[str, Any], now: datetime, total_pause: int
) -> None:
    """
    Lets the coupled countdown continue with the remaining individual speaking
    time of a speaker who resumes after a pause or an interposed question.
    `total_pause` already contains the pause that ends now.
    """
    elapsed = int((now - speaker["begin_time"]).total_seconds()) - total_pause
    gruene_start_los_countdown(
        action, speaker["meeting_id"], speaker["gruene_speaking_time"] - elapsed
    )


@register_action("speaker.gruene_set_speaking_time")
class SpeakerGrueneSetSpeakingTime(SingularActionMixin, UpdateAction):
    """
    Sets or removes (null) the individual speaking time of a speaker.

    If the speaker is currently speaking, the coupled countdown is adjusted at
    once: the remaining time becomes the new speaking time minus the time
    already spoken.
    """

    model = Speaker()
    schema = DefaultSchema(Speaker()).get_update_schema(
        required_properties=["gruene_speaking_time"],
    )
    permission = Permissions.ListOfSpeakers.CAN_MANAGE

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        speaker = self.datastore.get(
            fqid_from_collection_and_id(self.model.collection, instance["id"]),
            [
                "meeting_id",
                "list_of_speakers_id",
                "begin_time",
                "end_time",
                "pause_time",
                "total_pause",
            ],
        )
        if speaker.get("begin_time") and not speaker.get("end_time"):
            self.adjust_current_countdown(speaker, instance["gruene_speaking_time"])
        return instance

    def adjust_current_countdown(
        self, speaker: dict[str, Any], seconds: int | None
    ) -> None:
        if speaker.get("pause_time") and self.someone_else_is_speaking(speaker):
            # During an interposed question the countdown belongs to the person
            # asking. The new time takes effect when this speaker continues
            # (speaker.unpause, see gruene_continue_los_countdown).
            return
        countdown = _coupled_los_countdown(self, speaker["meeting_id"])
        if not countdown:
            return
        if seconds is None:
            seconds = countdown.get("default_time") or 0
        now = datetime.now(ZoneInfo("UTC"))
        spoken_until = speaker.get("pause_time") or now
        elapsed = int((spoken_until - speaker["begin_time"]).total_seconds()) - (
            speaker.get("total_pause") or 0
        )
        remaining = seconds - elapsed
        if speaker.get("pause_time"):
            countdown_data = {"running": False, "countdown_time": remaining}
        else:
            countdown_data = {
                "running": True,
                "countdown_time": round(time()) + remaining,
            }
        self.execute_other_action(
            ProjectorCountdownUpdate, [{"id": countdown["id"], **countdown_data}]
        )

    def someone_else_is_speaking(self, speaker: dict[str, Any]) -> bool:
        return self.datastore.exists(
            self.model.collection,
            And(
                FilterOperator("meeting_id", "=", speaker["meeting_id"]),
                FilterOperator(
                    "list_of_speakers_id", "=", speaker["list_of_speakers_id"]
                ),
                FilterOperator("begin_time", "!=", None),
                FilterOperator("end_time", "=", None),
                FilterOperator("pause_time", "=", None),
            ),
        )
