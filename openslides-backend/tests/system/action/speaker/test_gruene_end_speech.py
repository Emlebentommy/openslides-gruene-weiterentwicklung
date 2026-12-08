"""
GRUENE (Fehlerbehebung zu OpenSlides 4.3.9): speaker.end_speech mit mehreren
Reden, so wie speaker.speak es intern aufruft. Beendet werden alle übergebenen
Reden, jede nur einmal, egal in welcher Reihenfolge die Datenbank sie liefert.

Speaker 890 ist die Hauptrede, 891 eine Zwischenfrage, 892 eine
Kurzintervention und 893 eine Zwischenfrage, die noch wartet.
"""

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from openslides_backend.action.actions.speaker.speech_state import SpeechState
from tests.system.action.base import BaseActionTestCase

QUESTION = {"speech_state": SpeechState.INTERPOSED_QUESTION}
INTERVENTION = {"speech_state": SpeechState.INTERVENTION}


class SpeakerGrueneEndSpeechTester(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.set_models(
            {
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

    def set_interrupted_main_speech(self) -> None:
        """890 was interrupted 10 seconds ago by the interposed question 891."""
        self.set_models(
            {
                "speaker/890": {
                    "begin_time": self.ago(100),
                    "pause_time": self.ago(10),
                },
                "speaker/891": {**QUESTION, "begin_time": self.ago(10)},
            }
        )

    def end_speeches(self, *ids: int) -> None:
        """Like speaker.speak: one call of speaker.end_speech with all ids."""
        self.execute_action_internally(
            "speaker.end_speech", [{"id": id_} for id_ in ids]
        )

    def assert_ended(self, id_: int, **fields: Any) -> None:
        speaker = self.assert_model_exists(f"speaker/{id_}", fields)
        assert speaker.get("end_time"), f"speaker/{id_} has not ended"

    def test_interposed_question_before_main_speech(self) -> None:
        self.set_interrupted_main_speech()
        self.end_speeches(891, 890)
        self.assert_ended(891)
        self.assert_ended(890, pause_time=None)
        assert 9 <= self.get_model("speaker/890")["total_pause"] <= 11

    def test_main_speech_before_interposed_question(self) -> None:
        """The main speech ends its question, which must not end twice."""
        self.set_interrupted_main_speech()
        self.end_speeches(890, 891)
        self.assert_ended(890, pause_time=None)
        self.assert_ended(891)

    def test_two_main_speeches(self) -> None:
        """A main speech left paused by the error is ended, too."""
        self.set_models(
            {
                "speaker/890": {
                    "begin_time": self.ago(100),
                    "pause_time": self.ago(50),
                },
                "speaker/891": {
                    **QUESTION,
                    "begin_time": self.ago(50),
                    "end_time": self.ago(40),
                },
                "speaker/892": {**INTERVENTION, "begin_time": self.ago(40)},
                "speaker/893": QUESTION,
            }
        )
        self.end_speeches(890, 892)
        self.assert_ended(890, pause_time=None)
        self.assert_ended(892)
        self.assert_model_not_exists("speaker/893")
