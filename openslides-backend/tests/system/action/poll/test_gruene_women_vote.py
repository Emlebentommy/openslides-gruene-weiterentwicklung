"""
GRUENE (Weiterentwicklungen II): Tests für das Frauenvotum.

Die Testumgebung hat keinen Abstimmungsdienst. Die Tests ersetzen ihn durch
einen Stub; dass er Stimmen von Nicht-Frauen ablehnt, prüfen die Go-Tests in
openslides-vote-service/vote/gruene_women_vote_test.go.
"""

from typing import Any
from unittest.mock import Mock, patch

from openslides_backend.models.models import Poll
from openslides_backend.shared.filters import FilterOperator
from tests.system.action.base import BaseActionTestCase

MALE = 1
FEMALE = 2
VOTE_ADAPTER = "openslides_backend.services.vote.adapter.VoteAdapter"


class GrueneWomenVoteTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting(meeting_data={"users_enable_vote_delegations": True})
        self.create_motion(1, 1)
        self.set_models(
            {
                "organization/1": {"enable_electronic_voting": True},
                "motion_state/1": {"allow_create_poll": True},
                "gender/1": {"name": "male"},
                "gender/2": {"name": "female"},
            }
        )
        self.user: dict[str, int] = {}
        for name, gender in [
            ("anna", FEMALE),
            ("bea", FEMALE),
            ("carl", MALE),
            ("dora", None),
        ]:
            user_id = self.create_user(name, [3])
            if gender:
                self.set_models({f"user/{user_id}": {"gender_id": gender}})
            self.user[name] = user_id

    def meeting_user_id(self, name: str) -> int:
        (meeting_user_id,) = self.datastore.filter(
            "meeting_user",
            FilterOperator("user_id", "=", self.user[name]),
            ["id"],
        ).keys()
        return meeting_user_id

    def delegate(self, name: str, to: str) -> None:
        self.set_models(
            {
                f"meeting_user/{self.meeting_user_id(name)}": {
                    "vote_delegated_to_id": self.meeting_user_id(to)
                }
            }
        )

    def create_poll(self, **data: Any) -> None:
        self.set_models(
            {
                "poll/1": {
                    "content_object_id": "motion/1",
                    "title": "Frauenvotum",
                    "type": Poll.TYPE_NAMED,
                    "pollmethod": "YNA",
                    "backend": "fast",
                    "state": Poll.STATE_STARTED,
                    "onehundred_percent_base": "YNA",
                    "meeting_id": 1,
                    "gruene_women_vote": True,
                    **data,
                },
                "group/3": {"poll_ids": [1]},
            }
        )

    def stop(self, voted: list[str] = []) -> list[int]:
        """Stops poll/1 and returns the user ids of entitled_users_at_stop."""
        with (
            patch(f"{VOTE_ADAPTER}.stop") as stop,
            patch(f"{VOTE_ADAPTER}.clear"),
        ):
            stop.return_value = {
                "votes": [],
                "user_ids": [self.user[name] for name in voted],
            }
            response = self.request("poll.stop", {"id": 1})
        self.assert_status_code(response, 200)
        poll = self.get_model("poll/1")
        return [entry["user_id"] for entry in poll["entitled_users_at_stop"]]

    def ids(self, *names: str) -> list[int]:
        return [self.user[name] for name in names]

    # poll.create and poll.update

    def test_create(self) -> None:
        response = self.request(
            "poll.create",
            {
                "title": "Frauenvotum",
                "type": Poll.TYPE_NAMED,
                "content_object_id": "motion/1",
                "pollmethod": "YNA",
                "options": [{"content_object_id": "motion/1"}],
                "meeting_id": 1,
                "onehundred_percent_base": "YNA",
                "entitled_group_ids": [3],
                "gruene_women_vote": True,
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("poll/1", {"gruene_women_vote": True})

    def test_create_default(self) -> None:
        response = self.request(
            "poll.create",
            {
                "title": "Abstimmung",
                "type": Poll.TYPE_ANALOG,
                "content_object_id": "motion/1",
                "pollmethod": "YNA",
                "options": [{"content_object_id": "motion/1"}],
                "meeting_id": 1,
                "onehundred_percent_base": "YNA",
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("poll/1", {"gruene_women_vote": False})

    def test_update_until_started(self) -> None:
        self.create_poll(state=Poll.STATE_CREATED, gruene_women_vote=False)
        response = self.request("poll.update", {"id": 1, "gruene_women_vote": True})
        self.assert_status_code(response, 200)
        self.assert_model_exists("poll/1", {"gruene_women_vote": True})

    def test_update_started_not_allowed(self) -> None:
        self.create_poll()
        response = self.request("poll.update", {"id": 1, "gruene_women_vote": False})
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"],
            "Following options are not allowed in this state and type: gruene_women_vote",
        )
        self.assert_model_exists("poll/1", {"gruene_women_vote": True})

    def test_update_analog_any_time(self) -> None:
        """With analog polls, the women's vote is only a label."""
        self.create_poll(
            type=Poll.TYPE_ANALOG, state=Poll.STATE_FINISHED, gruene_women_vote=False
        )
        response = self.request("poll.update", {"id": 1, "gruene_women_vote": True})
        self.assert_status_code(response, 200)
        self.assert_model_exists("poll/1", {"gruene_women_vote": True})

    # poll.stop: entitled_users_at_stop

    def test_stop_counts_only_women(self) -> None:
        self.create_poll()
        self.assertEqual(sorted(self.stop()), self.ids("anna", "bea"))

    def test_stop_without_women_vote(self) -> None:
        self.create_poll(gruene_women_vote=False)
        self.assertEqual(sorted(self.stop()), self.ids("anna", "bea", "carl", "dora"))

    def test_stop_vote_delegated_to_a_woman(self) -> None:
        """Anna holds the vote of Carl, so a woman casts it."""
        self.delegate("carl", "anna")
        self.create_poll()
        self.assertEqual(sorted(self.stop()), self.ids("anna", "bea", "carl"))

    def test_stop_vote_delegated_to_a_man(self) -> None:
        """Bea may still vote herself unless the meeting forbids it."""
        self.delegate("bea", "carl")
        self.create_poll()
        self.assertEqual(sorted(self.stop()), self.ids("anna", "bea"))

    def test_stop_vote_delegated_to_a_man_forbidden_to_vote(self) -> None:
        self.set_models({"meeting/1": {"users_forbid_delegator_to_vote": True}})
        self.delegate("bea", "carl")
        self.create_poll()
        self.assertEqual(sorted(self.stop()), self.ids("anna"))

    def test_stop_delegations_switched_off(self) -> None:
        """Without vote delegations, everybody votes themselves."""
        self.set_models({"meeting/1": {"users_enable_vote_delegations": False}})
        self.delegate("carl", "anna")
        self.delegate("bea", "carl")
        self.create_poll()
        self.assertEqual(sorted(self.stop()), self.ids("anna", "bea"))

    def test_stop_keeps_who_voted(self) -> None:
        """Only women can vote, so whoever voted was voted for by a woman."""
        self.create_poll()
        self.assertEqual(sorted(self.stop(["dora"])), self.ids("anna", "bea", "dora"))

    @patch(f"{VOTE_ADAPTER}.start")
    def test_start(self, start: Mock) -> None:
        """Starting does not change anything for women's votes."""
        self.create_poll(state=Poll.STATE_CREATED)
        response = self.request("poll.start", {"id": 1})
        self.assert_status_code(response, 200)
        start.assert_called_once_with(1)
        self.assert_model_exists(
            "poll/1", {"state": Poll.STATE_STARTED, "gruene_women_vote": True}
        )
