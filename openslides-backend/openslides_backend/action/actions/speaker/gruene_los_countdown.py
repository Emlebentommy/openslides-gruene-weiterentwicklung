"""
GRUENE: Redelisten-Countdown bei Interventionen, Zwischenfragen und
individuellen Redezeiten (Fehlerbehebung zu OpenSlides 4.3.9, ergänzt Wunsch 10).

OpenSlides speichert die Zeit einer Intervention oder Zwischenfrage (0, also
Stoppuhr) als default_time des Countdowns, und dort bleibt sie stehen. Ohne
diese Korrektur
- redet die unterbrochene Person nach einer Zwischenfrage mit einer Stoppuhr
  weiter statt mit ihrer Restzeit und
- bekommen alle folgenden Redner*innen die Zeit der Zwischenfrage oder
  Intervention, bis jemand den Countdown von Hand zurücksetzt.

Darum merkt sich der Countdown die normale Redezeit in
gruene_normal_default_time, solange default_time vorübergehend abweicht. Der
Countdown zeigt immer den Stand der Person, der er gerade gehört: wer redet,
sonst wer zuletzt unterbrochen wurde.
- speaker.speak: ihre volle Redezeit (individuelle Redezeit, sonst Zeit der
  Intervention bzw. Stoppuhr der Zwischenfrage, sonst normale Redezeit).
- speaker.unpause, wenn in der Pause jemand anderes geredet hat: ihre Restzeit,
  berechnet aus Beginn, Pausen und Redezeit.
- speaker.end_speech und speaker.delete: die Restzeit der Person, die
  weiterredet oder unterbrochen wartet. Gibt es niemanden, wieder die normale
  Redezeit.
- speaker.gruene_set_speaking_time: die neue Restzeit, wenn der Countdown der
  Person gehört.

Wer den Countdown während einer Intervention oder Zwischenfrage von Hand
ändert, ändert ihn nur für diese Rede.
"""

from collections.abc import Collection
from datetime import datetime
from time import time
from typing import Any
from zoneinfo import ZoneInfo

from ....shared.filters import And, FilterOperator
from ....shared.patterns import fqid_from_collection_and_id
from ...action import Action
from ..projector_countdown.gruene_update import ProjectorCountdownGrueneUpdate
from .speech_state import SpeechState

SPEAKER_FIELDS = [
    "id",
    "meeting_id",
    "list_of_speakers_id",
    "speech_state",
    "begin_time",
    "pause_time",
    "unpause_time",
    "total_pause",
    "gruene_speaking_time",
]


def gruene_start_los_countdown(
    action: Action, speaker: dict[str, Any], special_time: int | None
) -> None:
    """
    For speaker.speak: starts the coupled countdown with the full time of the
    speaker. `special_time` is what speaker.speak determined for interventions
    and interposed questions (0 = stopwatch), otherwise None.
    """
    if countdown := _los_countdown(action, speaker["meeting_id"]):
        _show_speaker(action, countdown, speaker, special_time, speaker["begin_time"])


def gruene_continue_los_countdown(
    action: Action, speaker: dict[str, Any], paused_at: datetime
) -> None:
    """
    For speaker.unpause, after the countdown was started again. If someone else
    spoke during the pause (an interposed question), the countdown holds their
    state. Then it is set to the remaining time of this speaker. `speaker`
    contains the updated fields (pause_time None, total_pause, unpause_time).
    """
    others = action.datastore.filter(
        "speaker",
        And(
            FilterOperator("meeting_id", "=", speaker["meeting_id"]),
            FilterOperator("list_of_speakers_id", "=", speaker["list_of_speakers_id"]),
            FilterOperator("begin_time", "!=", None),
        ),
        ["begin_time", "unpause_time"],
    )
    if not any(
        (time_ := other.get(field)) is not None and time_ >= paused_at
        for id_, other in others.items()
        if id_ != speaker["id"]
        for field in ("begin_time", "unpause_time")
    ):
        return
    if countdown := _los_countdown(action, speaker["meeting_id"]):
        _show_speaker(
            action,
            countdown,
            speaker,
            _special_time(action, speaker),
            speaker["unpause_time"],
        )


def gruene_after_speech_ended(
    action: Action, speaker: dict[str, Any], ended_ids: Collection[int]
) -> None:
    """
    For speaker.end_speech and speaker.delete, after the countdown was reset.
    The countdown shows the speaker who continues or waits after an
    interruption. If there is none, it gets the normal time back. `ended_ids`
    are all speakers that end or are deleted in this action.
    """
    countdown = _los_countdown(action, speaker["meeting_id"])
    if not countdown:
        return
    if owner := _countdown_owner(action, speaker, ended_ids):
        _show_speaker(
            action,
            countdown,
            owner,
            _special_time(action, owner),
            datetime.now(ZoneInfo("UTC")),
        )
    elif (normal := countdown.get("gruene_normal_default_time")) is not None:
        action.execute_other_action(
            ProjectorCountdownGrueneUpdate,
            [
                {
                    "id": countdown["id"],
                    "default_time": normal,
                    "gruene_normal_default_time": None,
                    "running": False,
                    "countdown_time": normal,
                }
            ],
        )


def gruene_speaking_time_changed(action: Action, speaker: dict[str, Any]) -> None:
    """
    For speaker.gruene_set_speaking_time: adjusts the countdown at once if it
    belongs to the speaker. Otherwise the new time takes effect when the
    speaker continues (speaker.unpause). `speaker` contains the new time.
    """
    countdown = _los_countdown(action, speaker["meeting_id"])
    if not countdown:
        return
    owner = _countdown_owner(action, speaker, ())
    if owner and owner["id"] == speaker["id"]:
        _show_speaker(
            action,
            countdown,
            speaker,
            _special_time(action, speaker),
            datetime.now(ZoneInfo("UTC")),
        )


def _los_countdown(action: Action, meeting_id: int) -> dict[str, Any] | None:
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
        ["id", "default_time", "gruene_normal_default_time"],
    )


def _special_time(action: Action, speaker: dict[str, Any]) -> int | None:
    """Like speaker.speak: the intervention time, 0 for interposed questions."""
    if speaker.get("speech_state") == SpeechState.INTERVENTION:
        meeting = action.datastore.get(
            fqid_from_collection_and_id("meeting", speaker["meeting_id"]),
            ["list_of_speakers_intervention_time"],
        )
        return meeting.get("list_of_speakers_intervention_time")
    if speaker.get("speech_state") == SpeechState.INTERPOSED_QUESTION:
        return 0
    return None


def _countdown_owner(
    action: Action, speaker: dict[str, Any], ended_ids: Collection[int]
) -> dict[str, Any] | None:
    """
    The speaker on the same list whose state the countdown shows: the one
    speaking, otherwise the one interrupted last.
    """
    current = action.datastore.filter(
        "speaker",
        And(
            FilterOperator("meeting_id", "=", speaker["meeting_id"]),
            FilterOperator("list_of_speakers_id", "=", speaker["list_of_speakers_id"]),
            FilterOperator("begin_time", "!=", None),
            FilterOperator("end_time", "=", None),
        ),
        SPEAKER_FIELDS,
    )
    active = [other for id_, other in current.items() if id_ not in ended_ids]
    if speaking := [other for other in active if other.get("pause_time") is None]:
        return max(
            speaking, key=lambda other: other.get("unpause_time") or other["begin_time"]
        )
    return max(active, key=lambda other: other["pause_time"], default=None)


def _show_speaker(
    action: Action,
    countdown: dict[str, Any],
    speaker: dict[str, Any],
    special_time: int | None,
    now: datetime,
) -> None:
    """Sets the countdown to the state of the speaker, running unless paused."""
    saved = countdown.get("gruene_normal_default_time")
    normal = saved if saved is not None else countdown.get("default_time") or 0
    individual = speaker.get("gruene_speaking_time")
    total = individual or (normal if special_time is None else special_time)
    # Clients show a countdown with default_time 0 as a stopwatch. As in
    # Wunsch 10, an individual time keeps the normal default_time, unless that
    # would show it as a stopwatch.
    if total == normal or (individual and normal != 0):
        default_time = normal
    else:
        default_time = total
    spoken = int(
        ((speaker.get("pause_time") or now) - speaker["begin_time"]).total_seconds()
    ) - (speaker.get("total_pause") or 0)
    remaining = total - spoken
    running = speaker.get("pause_time") is None
    action.execute_other_action(
        ProjectorCountdownGrueneUpdate,
        [
            {
                "id": countdown["id"],
                "default_time": default_time,
                "gruene_normal_default_time": (
                    None if default_time == normal else normal
                ),
                "running": running,
                "countdown_time": round(time()) + remaining if running else remaining,
            }
        ],
    )
