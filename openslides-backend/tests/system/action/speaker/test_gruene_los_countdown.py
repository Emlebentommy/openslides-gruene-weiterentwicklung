"""
GRUENE (Fehlerbehebung Redelisten-Countdown): Tests für den Countdown bei
Interventionen und Zwischenfragen. Siehe speaker/gruene_los_countdown.py.

Die normale Redezeit ist 180 Sekunden, eine Intervention dauert 100 Sekunden.
Speaker 890 ist die Hauptrednerin, 891 und 892 fragen oder intervenieren,
893 ist die nächste Rednerin.
"""

from datetime import datetime, timedelta
from time import time
from typing import Any
from unittest.mock import patch
from zoneinfo import ZoneInfo

from openslides_backend.action.actions.speaker.speech_state import SpeechState
from openslides_backend.services.database.extended_database import ExtendedDatabase
from tests.system.action.base import BaseActionTestCase

QUESTION = {"speech_state": SpeechState.INTERPOSED_QUESTION}
INTERVENTION = {"speech_state": SpeechState.INTERVENTION}


class SpeakerGrueneLosCountdownTester(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.set_models(
            {
                "meeting/1": {
                    "list_of_speakers_couple_countdown": True,
                    "list_of_speakers_countdown_id": 75,
                    "list_of_speakers_intervention_time": 100,
                },
                "projector_countdown/75": {
                    "title": "Redezeit",
                    "running": False,
                    "default_time": 180,
                    "countdown_time": 180.0,
                    "meeting_id": 1,
                },
                "user/7": {"username": "test_username1"},
                "meeting_user/7": {"meeting_id": 1, "user_id": 7},
                "group/1": {"meeting_user_ids": [7]},
                "topic/1337": {"title": "introduction", "meeting_id": 1},
                "agenda_item/1": {"content_object_id": "topic/1337", "meeting_id": 1},
                "list_of_speakers/23": {
                    "content_object_id": "topic/1337",
                    "meeting_id": 1,
                },
                **{
                    f"speaker/{id_}": {
                        "meeting_user_id": 7,
                        "list_of_speakers_id": 23,
                        "meeting_id": 1,
                    }
                    for id_ in (890, 891, 892, 893)
                },
            }
        )

    def ago(self, seconds: int) -> datetime:
        return datetime.now(ZoneInfo("UTC")) - timedelta(seconds=seconds)

    def set_state(self, countdown: dict[str, Any], **speakers: dict[str, Any]) -> None:
        """Sets the countdown and speakers given as s890=..., s891=..."""
        self.set_models(
            {
                "projector_countdown/75": countdown,
                **{f"speaker/{key[1:]}": value for key, value in speakers.items()},
            }
        )

    def assert_countdown(
        self,
        running: bool,
        remaining: int,
        default_time: int = 180,
        normal: int | None = None,
    ) -> None:
        """
        `remaining` is negative for a stopwatch (time spoken). `normal` is the
        saved normal time, None if default_time is the normal time.
        """
        countdown = self.assert_model_exists(
            "projector_countdown/75",
            {
                "running": running,
                "default_time": default_time,
                "gruene_normal_default_time": normal,
            },
        )
        value = countdown["countdown_time"] - (time() if running else 0)
        assert abs(value - remaining) <= 2, f"remaining {value}, not {remaining}"

    def request_ok(self, action: str, id_: int) -> None:
        response = self.request(action, {"id": id_})
        self.assert_status_code(response, 200)

    # interventions

    def test_speak_intervention_keeps_normal_time(self) -> None:
        self.set_models({"speaker/891": INTERVENTION})
        self.request_ok("speaker.speak", 891)
        self.assert_countdown(True, 100, default_time=100, normal=180)

    def test_end_intervention_restores_normal_time(self) -> None:
        self.set_state(
            {"running": True, "default_time": 100, "gruene_normal_default_time": 180},
            s891={**INTERVENTION, "begin_time": self.ago(50)},
        )
        self.request_ok("speaker.end_speech", 891)
        self.assert_countdown(False, 180)

    def test_next_speaker_after_intervention_gets_normal_time(self) -> None:
        self.set_state(
            {"running": True, "default_time": 100, "gruene_normal_default_time": 180},
            s891={**INTERVENTION, "begin_time": self.ago(50)},
        )
        self.request_ok("speaker.speak", 893)
        assert self.get_model("speaker/891").get("end_time")
        self.assert_countdown(True, 180)

    def test_delete_intervention_restores_normal_time(self) -> None:
        self.set_state(
            {"running": True, "default_time": 100, "gruene_normal_default_time": 180},
            s891={**INTERVENTION, "begin_time": self.ago(50)},
        )
        self.request_ok("speaker.delete", 891)
        self.assert_countdown(False, 180)

    def test_intervention_after_interrupted_interposed_question(self) -> None:
        """An intervention ends everything, the next speaker gets 180 again."""
        self.set_state(
            {"running": True, "default_time": 0, "gruene_normal_default_time": 180},
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(10)},
            s892=INTERVENTION,
        )
        self.request_ok("speaker.speak", 892)
        self.assert_countdown(True, 100, default_time=100, normal=180)
        self.request_ok("speaker.end_speech", 892)
        self.assert_countdown(False, 180)

    def test_intervention_with_interposed_question_first_in_database(self) -> None:
        """
        The same with the interposed question first in the database result.
        The database returns rows in no fixed order.
        """
        self.set_state(
            {"running": True, "default_time": 0, "gruene_normal_default_time": 180},
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(10)},
            s892=INTERVENTION,
        )
        filter_ = ExtendedDatabase.filter

        def question_first(
            database: ExtendedDatabase, *args: Any, **kwargs: Any
        ) -> dict[int, Any]:
            result = filter_(database, *args, **kwargs)
            return dict(sorted(result.items(), key=lambda item: item[0] != 891))

        with patch.object(ExtendedDatabase, "filter", question_first):
            self.request_ok("speaker.speak", 892)
        self.assert_model_exists("speaker/890", {"pause_time": None})
        assert self.get_model("speaker/890").get("end_time")
        self.assert_countdown(True, 100, default_time=100, normal=180)
        self.request_ok("speaker.end_speech", 892)
        self.assert_countdown(False, 180)

    # interposed questions

    def test_speak_interposed_question_keeps_normal_time(self) -> None:
        self.set_state(
            {"running": True, "countdown_time": round(time()) + 80.0},
            s890={"begin_time": self.ago(100)},
            s891=QUESTION,
        )
        self.request_ok("speaker.speak", 891)
        self.assert_countdown(True, 0, default_time=0, normal=180)

    def test_end_interposed_question_shows_remaining_time(self) -> None:
        self.set_state(
            {
                "running": True,
                "default_time": 0,
                "gruene_normal_default_time": 180,
                "countdown_time": round(time()) - 10.0,
            },
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(10)},
        )
        self.request_ok("speaker.end_speech", 891)
        self.assert_countdown(False, 90)

    def test_delete_interposed_question_shows_remaining_time(self) -> None:
        self.set_state(
            {
                "running": True,
                "default_time": 0,
                "gruene_normal_default_time": 180,
                "countdown_time": round(time()) - 10.0,
            },
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(10)},
        )
        self.request_ok("speaker.delete", 891)
        self.assert_countdown(False, 90)

    def test_unpause_after_interposed_question(self) -> None:
        """The countdown state as OpenSlides leaves it after the question."""
        self.set_state(
            {
                "running": False,
                "default_time": 0,
                "gruene_normal_default_time": 180,
                "countdown_time": 0.0,
            },
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(9), "end_time": self.ago(5)},
        )
        self.request_ok("speaker.unpause", 890)
        self.assert_countdown(True, 90)

    def test_unpause_while_interposed_question_speaks(self) -> None:
        self.set_state(
            {
                "running": True,
                "default_time": 0,
                "gruene_normal_default_time": 180,
                "countdown_time": round(time()) - 10.0,
            },
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(9)},
        )
        self.request_ok("speaker.unpause", 890)
        assert self.get_model("speaker/891").get("pause_time")
        self.assert_countdown(True, 90)

    def test_end_paused_interposed_question_keeps_running_countdown(self) -> None:
        self.set_state(
            {"running": True, "countdown_time": round(time()) + 100.0},
            s890={
                "begin_time": self.ago(100),
                "unpause_time": self.ago(9),
                "total_pause": 20,
            },
            s891={**QUESTION, "begin_time": self.ago(30), "pause_time": self.ago(10)},
        )
        self.request_ok("speaker.end_speech", 891)
        self.assert_countdown(True, 100)

    def test_unpause_interposed_question_after_main_speaker(self) -> None:
        """The question continues with its stopwatch."""
        self.set_state(
            {"running": True, "countdown_time": round(time()) + 90.0},
            s890={
                "begin_time": self.ago(100),
                "unpause_time": self.ago(19),
                "total_pause": 10,
            },
            s891={**QUESTION, "begin_time": self.ago(30), "pause_time": self.ago(20)},
        )
        self.request_ok("speaker.unpause", 891)
        assert self.get_model("speaker/890").get("pause_time")
        self.assert_countdown(True, -10, default_time=0, normal=180)

    def test_end_main_speaker_with_interposed_question(self) -> None:
        self.set_state(
            {
                "running": True,
                "default_time": 0,
                "gruene_normal_default_time": 180,
                "countdown_time": round(time()) - 10.0,
            },
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(10)},
        )
        self.request_ok("speaker.end_speech", 890)
        assert self.get_model("speaker/891").get("end_time")
        self.assert_countdown(False, 180)

    def test_nested_interposed_questions(self) -> None:
        self.set_state(
            {
                "running": True,
                "default_time": 0,
                "gruene_normal_default_time": 180,
                "countdown_time": round(time()) - 10.0,
            },
            s890={"begin_time": self.ago(100), "pause_time": self.ago(20)},
            s891={**QUESTION, "begin_time": self.ago(20), "pause_time": self.ago(10)},
            s892={**QUESTION, "begin_time": self.ago(9)},
        )
        self.request_ok("speaker.end_speech", 892)
        self.assert_countdown(False, -10, default_time=0, normal=180)
        self.request_ok("speaker.unpause", 891)
        self.assert_countdown(True, -10, default_time=0, normal=180)
        self.request_ok("speaker.end_speech", 891)
        self.assert_countdown(False, 100)
        self.request_ok("speaker.unpause", 890)
        self.assert_countdown(True, 100)

    def test_whole_flow_with_interposed_question(self) -> None:
        self.set_models({"speaker/891": QUESTION})
        self.request_ok("speaker.speak", 890)
        self.assert_countdown(True, 180)
        self.request_ok("speaker.speak", 891)
        self.assert_countdown(True, 0, default_time=0, normal=180)
        self.request_ok("speaker.end_speech", 891)
        self.assert_countdown(False, 180)
        self.request_ok("speaker.unpause", 890)
        self.assert_countdown(True, 180)
        self.request_ok("speaker.end_speech", 890)
        self.assert_countdown(False, 180)
        self.request_ok("speaker.speak", 893)
        self.assert_countdown(True, 180)

    # other cases

    def test_individual_time_with_stopwatch_as_normal_time(self) -> None:
        self.set_state(
            {"default_time": 0, "countdown_time": 0.0},
            s890={"gruene_speaking_time": 300},
        )
        self.request_ok("speaker.speak", 890)
        self.assert_countdown(True, 300, default_time=300, normal=0)
        self.request_ok("speaker.end_speech", 890)
        self.assert_countdown(False, 0, default_time=0)

    def test_set_speaking_time_after_interposed_question(self) -> None:
        self.set_state(
            {"running": False, "countdown_time": 90.0},
            s890={"begin_time": self.ago(100), "pause_time": self.ago(10)},
            s891={**QUESTION, "begin_time": self.ago(10), "end_time": self.ago(5)},
        )
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 300}
        )
        self.assert_status_code(response, 200)
        self.assert_countdown(False, 210)

    def test_uncoupled_countdown_unchanged(self) -> None:
        self.set_models(
            {
                "meeting/1": {"list_of_speakers_couple_countdown": False},
                "speaker/891": INTERVENTION,
            }
        )
        self.request_ok("speaker.speak", 891)
        self.request_ok("speaker.end_speech", 891)
        self.assert_countdown(False, 180)

    def test_internal_countdown_action_not_public(self) -> None:
        response = self.request(
            "projector_countdown.gruene_update",
            {"id": 75, "gruene_normal_default_time": 10},
            internal=False,
        )
        self.assert_status_code(response, 400)
        self.assertIn("does not exist", response.json["message"])
        self.assert_model_exists(
            "projector_countdown/75", {"gruene_normal_default_time": None}
        )
