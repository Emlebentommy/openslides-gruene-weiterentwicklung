"""GRUENE (Wunsch 10): Tests für die individuelle Redezeit."""

from datetime import datetime, timedelta
from math import ceil, floor
from time import time
from typing import Any
from zoneinfo import ZoneInfo

from openslides_backend.action.actions.speaker.speech_state import SpeechState
from openslides_backend.permissions.permissions import Permissions
from tests.system.action.base import BaseActionTestCase


class SpeakerGrueneSpeakingTimeTester(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.models: dict[str, dict[str, Any]] = {
            "user/7": {"username": "test_username1"},
            "meeting_user/7": {"meeting_id": 1, "user_id": 7},
            "group/1": {"meeting_user_ids": [7]},
            "topic/1337": {"title": "introduction", "meeting_id": 1},
            "agenda_item/1": {"content_object_id": "topic/1337", "meeting_id": 1},
            "list_of_speakers/23": {
                "content_object_id": "topic/1337",
                "meeting_id": 1,
            },
            "speaker/890": {
                "meeting_user_id": 7,
                "list_of_speakers_id": 23,
                "meeting_id": 1,
            },
        }
        self.set_models(self.models)

    def add_coupled_countdown(self) -> None:
        self.set_models(
            {
                "meeting/1": {
                    "list_of_speakers_couple_countdown": True,
                    "list_of_speakers_countdown_id": 75,
                },
                "projector_countdown/75": {
                    "title": "Redezeit",
                    "running": False,
                    "default_time": 180,
                    "countdown_time": 180.0,
                    "meeting_id": 1,
                },
            }
        )

    def add_second_speaker(self, speaker: dict[str, Any] = {}) -> None:
        self.set_models(
            {
                "speaker/891": {
                    "meeting_user_id": 7,
                    "list_of_speakers_id": 23,
                    "meeting_id": 1,
                    **speaker,
                }
            }
        )

    def ago(self, seconds: int) -> datetime:
        return datetime.now(ZoneInfo("UTC")) - timedelta(seconds=seconds)

    def assert_remaining(self, countdown: dict[str, Any], remaining: int) -> None:
        """For a running countdown, countdown_time is its end as timestamp."""
        assert floor(time()) - 2 <= countdown["countdown_time"] - remaining
        assert countdown["countdown_time"] - remaining <= ceil(time()) + 2

    # speaker.gruene_set_speaking_time

    def test_set_speaking_time(self) -> None:
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("speaker/890", {"gruene_speaking_time": 600})

    def test_remove_speaking_time(self) -> None:
        self.set_models({"speaker/890": {"gruene_speaking_time": 600}})
        response = self.request(
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": None},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("speaker/890", {"gruene_speaking_time": None})

    def test_set_speaking_time_too_small(self) -> None:
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 0}
        )
        self.assert_status_code(response, 400)
        self.assert_model_exists("speaker/890", {"gruene_speaking_time": None})

    def test_set_speaking_time_waiting_speaker_keeps_countdown(self) -> None:
        self.add_coupled_countdown()
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "projector_countdown/75",
            {"running": False, "default_time": 180, "countdown_time": 180.0},
        )

    def test_set_speaking_time_current_speaker(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {"begin_time": self.ago(100)},
                "projector_countdown/75": {
                    "running": True,
                    "countdown_time": floor(time()) + 80,
                },
            }
        )
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True, "default_time": 180}
        )
        self.assert_remaining(countdown, 500)

    def test_set_speaking_time_current_speaker_with_pauses(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {"begin_time": self.ago(100), "total_pause": 30},
                "projector_countdown/75": {"running": True},
            }
        )
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        countdown = self.get_model("projector_countdown/75")
        self.assert_remaining(countdown, 530)

    def test_set_speaking_time_paused_speaker(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {
                    "begin_time": self.ago(100),
                    "pause_time": self.ago(40),
                },
                "projector_countdown/75": {"running": False, "countdown_time": 120.0},
            }
        )
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": False, "default_time": 180}
        )
        assert 538 <= countdown["countdown_time"] <= 542

    def test_set_speaking_time_during_interposed_question(self) -> None:
        self.add_coupled_countdown()
        self.add_second_speaker(
            {
                "speech_state": SpeechState.INTERPOSED_QUESTION,
                "begin_time": self.ago(10),
            }
        )
        self.set_models(
            {
                "speaker/890": {
                    "begin_time": self.ago(100),
                    "pause_time": self.ago(10),
                },
                "projector_countdown/75": {"running": True, "countdown_time": 5000.0},
            }
        )
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("speaker/890", {"gruene_speaking_time": 600})
        self.assert_model_exists(
            "projector_countdown/75", {"running": True, "countdown_time": 5000.0}
        )

    def test_remove_speaking_time_current_speaker(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {
                    "begin_time": self.ago(100),
                    "gruene_speaking_time": 600,
                },
                "projector_countdown/75": {"running": True},
            }
        )
        response = self.request(
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": None},
        )
        self.assert_status_code(response, 200)
        countdown = self.get_model("projector_countdown/75")
        self.assert_remaining(countdown, 80)

    def test_set_speaking_time_finished_speaker(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {"speaker/890": {"begin_time": self.ago(100), "end_time": self.ago(10)}}
        )
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 600}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "projector_countdown/75", {"running": False, "countdown_time": 180.0}
        )

    def test_set_speaking_time_no_permissions(self) -> None:
        self.base_permission_test(
            self.models,
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": 600},
        )

    def test_set_speaking_time_permissions(self) -> None:
        self.base_permission_test(
            self.models,
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": 600},
            Permissions.ListOfSpeakers.GRUENE_CAN_MANAGE_SPEAKING_TIME,
        )

    def test_set_speaking_time_permissions_can_manage(self) -> None:
        """Ä4: "Can manage list of speakers" includes the new permission."""
        self.base_permission_test(
            self.models,
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": 600},
            Permissions.ListOfSpeakers.CAN_MANAGE,
        )

    def test_set_speaking_time_permissions_can_see_not_enough(self) -> None:
        """Ä4: Seeing individual speaking times does not allow setting them."""
        self.base_permission_test(
            self.models,
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": 600},
            Permissions.ListOfSpeakers.GRUENE_CAN_SEE_SPEAKING_TIME,
            fail=True,
        )

    def test_set_own_speaking_time_not_allowed(self) -> None:
        """Speakers must not extend their own time, unlike their own note."""
        self.base_permission_test(
            self.models,
            "speaker.gruene_set_speaking_time",
            {"id": 890, "gruene_speaking_time": 600},
            Permissions.ListOfSpeakers.CAN_BE_SPEAKER,
            fail=True,
        )

    # speaker.speak with individual speaking time

    def test_speak_with_speaking_time(self) -> None:
        self.add_coupled_countdown()
        self.set_models({"speaker/890": {"gruene_speaking_time": 600}})
        response = self.request("speaker.speak", {"id": 890})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True, "default_time": 180}
        )
        self.assert_remaining(countdown, 600)

    def test_speak_without_speaking_time(self) -> None:
        self.add_coupled_countdown()
        response = self.request("speaker.speak", {"id": 890})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True, "default_time": 180}
        )
        self.assert_remaining(countdown, 180)

    def test_speak_intervention_with_speaking_time(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "meeting/1": {"list_of_speakers_intervention_time": 100},
                "speaker/890": {
                    "speech_state": SpeechState.INTERVENTION,
                    "gruene_speaking_time": 600,
                },
            }
        )
        response = self.request("speaker.speak", {"id": 890})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True, "default_time": 180}
        )
        self.assert_remaining(countdown, 600)

    def test_next_speaker_gets_default_time_again(self) -> None:
        """After a speaker with 10 minutes the next one gets the normal 3."""
        self.add_coupled_countdown()
        self.add_second_speaker()
        self.set_models({"speaker/890": {"gruene_speaking_time": 600}})
        response = self.request("speaker.speak", {"id": 890})
        self.assert_status_code(response, 200)
        response = self.request("speaker.speak", {"id": 891})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True, "default_time": 180}
        )
        self.assert_remaining(countdown, 180)

    def test_end_speech_resets_to_default_time(self) -> None:
        self.add_coupled_countdown()
        self.set_models({"speaker/890": {"gruene_speaking_time": 600}})
        response = self.request("speaker.speak", {"id": 890})
        self.assert_status_code(response, 200)
        response = self.request("speaker.end_speech", {"id": 890})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "projector_countdown/75",
            {"running": False, "default_time": 180, "countdown_time": 180},
        )

    def test_speak_with_speaking_time_uncoupled_countdown(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "meeting/1": {"list_of_speakers_couple_countdown": False},
                "speaker/890": {"gruene_speaking_time": 600},
            }
        )
        response = self.request("speaker.speak", {"id": 890})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "projector_countdown/75", {"running": False, "countdown_time": 180.0}
        )

    # speaker.unpause

    def test_unpause_continues_with_remaining_speaking_time(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {
                    "gruene_speaking_time": 600,
                    "begin_time": self.ago(100),
                    "pause_time": self.ago(40),
                },
                "projector_countdown/75": {"running": False, "countdown_time": 540.0},
            }
        )
        response = self.request("speaker.unpause", {"id": 890})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True, "default_time": 180}
        )
        self.assert_remaining(countdown, 540)

    def test_speaking_time_survives_interposed_question(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {
                    "gruene_speaking_time": 600,
                    "begin_time": self.ago(100),
                },
                "projector_countdown/75": {
                    "running": True,
                    "countdown_time": round(time()) + 500.0,
                },
            }
        )
        self.add_second_speaker({"speech_state": SpeechState.INTERPOSED_QUESTION})
        response = self.request("speaker.speak", {"id": 891})
        self.assert_status_code(response, 200)
        response = self.request("speaker.end_speech", {"id": 891})
        self.assert_status_code(response, 200)
        response = self.request("speaker.unpause", {"id": 890})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True}
        )
        self.assert_remaining(countdown, 500)

    def test_speaking_time_changed_during_interposed_question(self) -> None:
        self.add_coupled_countdown()
        self.set_models(
            {
                "speaker/890": {
                    "gruene_speaking_time": 600,
                    "begin_time": self.ago(100),
                },
            }
        )
        self.add_second_speaker({"speech_state": SpeechState.INTERPOSED_QUESTION})
        response = self.request("speaker.speak", {"id": 891})
        self.assert_status_code(response, 200)
        response = self.request(
            "speaker.gruene_set_speaking_time", {"id": 890, "gruene_speaking_time": 300}
        )
        self.assert_status_code(response, 200)
        response = self.request("speaker.unpause", {"id": 890})
        self.assert_status_code(response, 200)
        countdown = self.assert_model_exists(
            "projector_countdown/75", {"running": True}
        )
        self.assert_remaining(countdown, 200)
