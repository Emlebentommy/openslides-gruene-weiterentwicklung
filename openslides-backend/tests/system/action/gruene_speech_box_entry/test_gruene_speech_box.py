"""GRUENE (Weiterentwicklungen II): Tests für die Redeboxen."""

from datetime import datetime
from random import Random
from typing import Any
from unittest import TestCase
from zoneinfo import ZoneInfo

from openslides_backend.action.actions.gruene_speech_box_entry.logic import (
    GrueneBoxEntry,
    gruene_draw,
)
from openslides_backend.permissions.management_levels import OrganizationManagementLevel
from openslides_backend.permissions.permissions import Permissions
from openslides_backend.shared.filters import FilterOperator
from tests.system.action.base import BaseActionTestCase

MALE = 1
FEMALE = 2
LOS = 1


class GrueneDrawTest(TestCase):
    def entries(self, boxes: str) -> list[GrueneBoxEntry]:
        """One entry per letter: w = box for women, o = open box."""
        return [
            GrueneBoxEntry(index + 1, "women" if box == "w" else "open", index + 101)
            for index, box in enumerate(boxes)
        ]

    def boxes(self, entries: list[GrueneBoxEntry]) -> str:
        return "".join("w" if entry.box == "women" else "o" for entry in entries)

    def test_unquoted(self) -> None:
        draw = gruene_draw(self.entries("wwooo"), 3, False, rng=Random(1))
        self.assertEqual(len(draw.entries), 3)
        self.assertEqual(len({entry.id for entry in draw.entries}), 3)
        self.assertTrue(draw.women_next)
        # Not more than there are.
        self.assertEqual(len(gruene_draw(self.entries("wo"), 5, False).entries), 2)
        self.assertEqual(gruene_draw([], 3, True).entries, [])

    def test_unquoted_is_random(self) -> None:
        orders = {
            tuple(
                entry.id
                for entry in gruene_draw(
                    self.entries("ooooo"), 5, False, rng=Random(seed)
                ).entries
            )
            for seed in range(20)
        }
        self.assertGreater(len(orders), 1)

    def test_quoted_alternates_beginning_with_women(self) -> None:
        draw = gruene_draw(self.entries("wwwooo"), 6, True, rng=Random(2))
        self.assertEqual(self.boxes(draw.entries), "wowowo")
        self.assertTrue(draw.women_next)

    def test_quoted_continues_with_other_box(self) -> None:
        draw = gruene_draw(self.entries("wooo"), 4, True, rng=Random(3))
        self.assertEqual(self.boxes(draw.entries), "wooo")
        self.assertTrue(draw.women_next)
        draw = gruene_draw(self.entries("wwwo"), 4, True, rng=Random(3))
        self.assertEqual(self.boxes(draw.entries), "woww")
        self.assertFalse(draw.women_next)

    def test_quoted_partial_draws(self) -> None:
        draw = gruene_draw(self.entries("wwoo"), 1, True, women_next=False)
        self.assertEqual(self.boxes(draw.entries), "o")
        self.assertTrue(draw.women_next)
        draw = gruene_draw(self.entries("wwoo"), 3, True)
        self.assertEqual(self.boxes(draw.entries), "wow")
        self.assertFalse(draw.women_next)


class GrueneSpeechBoxTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting(meeting_data={"gruene_speech_box_enabled": True})
        self.create_topic(LOS, 1)
        self.set_models({"gender/1": {"name": "male"}, "gender/2": {"name": "female"}})
        self.mu: dict[str, int] = {}
        for name, gender in [
            ("anna", FEMALE),
            ("bea", FEMALE),
            ("carl", MALE),
            ("dora", FEMALE),
            ("emil", MALE),
        ]:
            user_id = self.create_user(name, [3])
            self.set_models({f"user/{user_id}": {"gender_id": gender}})
            self.mu[name] = self.meeting_user_id(user_id)
        # The request user takes part in the meeting without managing lists.
        self.set_organization_management_level(None)
        self.set_user_groups(1, [3])
        self.set_group_permissions(
            3,
            [
                Permissions.ListOfSpeakers.CAN_SEE,
                Permissions.ListOfSpeakers.CAN_BE_SPEAKER,
            ],
        )
        self.mu["self"] = self.meeting_user_id(1)

    def meeting_user_id(self, user_id: int) -> int:
        (meeting_user_id,) = self.datastore.filter(
            "meeting_user",
            FilterOperator("user_id", "=", user_id),
            ["id"],
            lock_result=False,
        )
        return meeting_user_id

    def manage(self) -> None:
        self.add_group_permissions(3, [Permissions.ListOfSpeakers.CAN_MANAGE])

    def set_meeting(self, data: dict[str, Any]) -> None:
        self.update_model("meeting/1", data)

    def go_in(self, name: str = "self", box: str | None = None) -> Any:
        data: dict[str, Any] = {
            "list_of_speakers_id": LOS,
            "meeting_user_id": self.mu[name],
        }
        if box:
            data["box"] = box
        return self.request("gruene_speech_box_entry.create", data)

    def fill_box(self, people: dict[str, str]) -> None:
        self.set_models(
            {
                f"gruene_speech_box_entry/{index}": {
                    "list_of_speakers_id": LOS,
                    "meeting_user_id": self.mu[name],
                    "box": box,
                    "meeting_id": 1,
                }
                for index, (name, box) in enumerate(people.items(), start=1)
            }
        )

    def entries(self) -> dict[int, str]:
        """meeting_user_id -> box"""
        entries = self.datastore.filter(
            "gruene_speech_box_entry",
            FilterOperator("list_of_speakers_id", "=", LOS),
            ["meeting_user_id", "box"],
            lock_result=False,
        )
        return {entry["meeting_user_id"]: entry["box"] for entry in entries.values()}

    def speakers(self) -> list[int]:
        """The meeting users of the speakers, ordered by weight."""
        speakers = self.datastore.filter(
            "speaker",
            FilterOperator("list_of_speakers_id", "=", LOS),
            ["meeting_user_id", "weight"],
            lock_result=False,
        )
        return [
            speaker["meeting_user_id"]
            for speaker in sorted(speakers.values(), key=lambda s: s["weight"])
        ]

    def assert_message(self, response: Any, code: int, message: str) -> None:
        self.assert_status_code(response, code)
        self.assertIn(message, response.json["message"])

    def draw(self, count: int) -> Any:
        return self.request(
            "list_of_speakers.gruene_draw_speech_box", {"id": LOS, "count": count}
        )

    # gruene_speech_box_entry.create

    def test_create_self(self) -> None:
        response = self.go_in()
        self.assert_status_code(response, 200)
        entry = self.get_model("gruene_speech_box_entry/1")
        self.assertEqual(entry["meeting_user_id"], self.mu["self"])
        self.assertEqual(entry["box"], "open")
        self.assertEqual(entry["meeting_id"], 1)
        self.assertIsNotNone(entry.get("created"))
        self.assert_model_exists(
            f"list_of_speakers/{LOS}", {"gruene_speech_box_entry_ids": [1]}
        )

    def test_create_disabled(self) -> None:
        self.set_meeting({"gruene_speech_box_enabled": False})
        self.assert_message(
            self.go_in(), 400, "The speech box is not switched on in this meeting."
        )

    def test_create_box_for_women(self) -> None:
        self.set_meeting({"gruene_speech_box_quoted": True})
        self.update_model("user/1", {"gender_id": FEMALE})
        self.assert_status_code(self.go_in(box="women"), 200)
        self.assertEqual(self.entries(), {self.mu["self"]: "women"})

    def test_create_box_for_women_not_quoted(self) -> None:
        self.update_model("user/1", {"gender_id": FEMALE})
        self.assert_message(
            self.go_in(box="women"), 400, "This meeting has no speech box for women."
        )

    def test_create_box_for_women_only_women(self) -> None:
        self.set_meeting({"gruene_speech_box_quoted": True})
        message = "Only women can go into the speech box for women."
        self.assert_message(self.go_in(box="women"), 400, message)
        self.update_model("user/1", {"gender_id": MALE})
        self.assert_message(self.go_in(box="women"), 400, message)
        # The open box is open for everybody.
        self.assert_status_code(self.go_in(box="open"), 200)

    def test_create_twice(self) -> None:
        self.set_meeting({"gruene_speech_box_quoted": True})
        self.update_model("user/1", {"gender_id": FEMALE})
        self.assert_status_code(self.go_in(), 200)
        message = (
            "The participant is already in the speech box of this list of speakers."
        )
        self.assert_message(self.go_in(), 400, message)
        self.assert_message(self.go_in(box="women"), 400, message)

    def test_create_while_waiting(self) -> None:
        self.set_models(
            {
                "speaker/1": {
                    "list_of_speakers_id": LOS,
                    "meeting_user_id": self.mu["self"],
                    "meeting_id": 1,
                    "weight": 1,
                }
            }
        )
        self.assert_message(
            self.go_in(), 400, "The participant is already on the list of speakers."
        )
        self.set_meeting({"list_of_speakers_allow_multiple_speakers": True})
        self.assert_status_code(self.go_in(), 200)

    def test_create_after_speech_or_with_point_of_order(self) -> None:
        self.set_models(
            {
                "speaker/1": {
                    "list_of_speakers_id": LOS,
                    "meeting_user_id": self.mu["self"],
                    "meeting_id": 1,
                    "weight": 1,
                    "begin_time": datetime.fromtimestamp(1700000000, ZoneInfo("UTC")),
                    "end_time": datetime.fromtimestamp(1700000060, ZoneInfo("UTC")),
                },
                "speaker/2": {
                    "list_of_speakers_id": LOS,
                    "meeting_user_id": self.mu["self"],
                    "meeting_id": 1,
                    "weight": 2,
                    "point_of_order": True,
                },
            }
        )
        self.assert_status_code(self.go_in(), 200)

    def test_create_closed(self) -> None:
        self.set_models({f"list_of_speakers/{LOS}": {"closed": True}})
        self.assert_message(self.go_in(), 400, "The list of speakers is closed.")
        self.manage()
        self.assert_status_code(self.go_in(), 200)

    def test_create_present_users_only(self) -> None:
        self.set_meeting({"list_of_speakers_present_users_only": True})
        self.assert_message(
            self.go_in(), 400, "Only present users can be on the list of speakers."
        )
        self.set_models({"meeting/1": {"present_user_ids": [1]}})
        self.assert_status_code(self.go_in(), 200)

    def test_create_for_others(self) -> None:
        response = self.go_in("anna")
        self.assert_message(
            response, 403, "Missing Permission: list_of_speakers.can_manage"
        )
        self.manage()
        self.assert_status_code(self.go_in("anna"), 200)

    def test_create_no_permission(self) -> None:
        self.set_group_permissions(3, [Permissions.ListOfSpeakers.CAN_SEE])
        self.assert_message(
            self.go_in(), 403, "Missing Permission: list_of_speakers.can_be_speaker"
        )

    def test_create_delegator(self) -> None:
        self.set_meeting(
            {
                "users_enable_vote_delegations": True,
                "users_forbid_delegator_in_list_of_speakers": True,
            }
        )
        self.update_model(
            f"meeting_user/{self.mu['self']}", {"vote_delegated_to_id": self.mu["anna"]}
        )
        self.assert_message(
            self.go_in(), 403, "Missing Permission: list_of_speakers.can_manage"
        )

    # gruene_speech_box_entry.delete

    def test_delete_own(self) -> None:
        self.fill_box({"self": "open", "anna": "open"})
        response = self.request("gruene_speech_box_entry.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assertEqual(self.entries(), {self.mu["anna"]: "open"})

    def test_delete_other(self) -> None:
        self.fill_box({"self": "open", "anna": "open"})
        response = self.request("gruene_speech_box_entry.delete", {"id": 2})
        self.assert_message(
            response, 403, "Missing Permission: list_of_speakers.can_manage"
        )
        self.manage()
        response = self.request("gruene_speech_box_entry.delete", {"id": 2})
        self.assert_status_code(response, 200)
        self.assertEqual(self.entries(), {self.mu["self"]: "open"})

    # speaker.create

    def test_speaker_create_self_through_the_box(self) -> None:
        data = {"list_of_speakers_id": LOS, "meeting_user_id": self.mu["self"]}
        self.assert_message(
            self.request("speaker.create", data),
            400,
            "To get on the list of speakers, please go into the speech box.",
        )
        self.set_meeting({"gruene_speech_box_enabled": False})
        self.assert_status_code(self.request("speaker.create", data), 200)

    def test_speaker_create_self_point_of_order(self) -> None:
        self.set_meeting({"list_of_speakers_enable_point_of_order_speakers": True})
        response = self.request(
            "speaker.create",
            {
                "list_of_speakers_id": LOS,
                "meeting_user_id": self.mu["self"],
                "point_of_order": True,
            },
        )
        self.assert_status_code(response, 200)

    def test_speaker_create_self_as_manager(self) -> None:
        self.manage()
        response = self.request(
            "speaker.create",
            {"list_of_speakers_id": LOS, "meeting_user_id": self.mu["self"]},
        )
        self.assert_status_code(response, 200)

    def test_speaker_create_leaves_box(self) -> None:
        self.fill_box({"anna": "open", "carl": "open"})
        self.manage()
        response = self.request(
            "speaker.create",
            {"list_of_speakers_id": LOS, "meeting_user_id": self.mu["anna"]},
        )
        self.assert_status_code(response, 200)
        self.assertEqual(self.entries(), {self.mu["carl"]: "open"})
        self.assertEqual(self.speakers(), [self.mu["anna"]])

    def test_speaker_create_point_of_order_stays_in_box(self) -> None:
        self.set_meeting({"list_of_speakers_enable_point_of_order_speakers": True})
        self.fill_box({"self": "open"})
        response = self.request(
            "speaker.create",
            {
                "list_of_speakers_id": LOS,
                "meeting_user_id": self.mu["self"],
                "point_of_order": True,
            },
        )
        self.assert_status_code(response, 200)
        self.assertEqual(self.entries(), {self.mu["self"]: "open"})

    # list_of_speakers.gruene_draw_speech_box

    def test_draw(self) -> None:
        self.manage()
        self.fill_box({"anna": "open", "bea": "open", "carl": "open"})
        response = self.draw(2)
        self.assert_status_code(response, 200)
        drawn = response.json["results"][0][0]["drawn_meeting_user_ids"]
        self.assertEqual(len(drawn), 2)
        self.assertEqual(self.speakers(), drawn)
        (rest,) = self.entries()
        self.assertEqual(
            {rest, *drawn}, {self.mu["anna"], self.mu["bea"], self.mu["carl"]}
        )

    def test_draw_to_the_end_of_the_list(self) -> None:
        self.manage()
        self.set_models(
            {
                "speaker/1": {
                    "list_of_speakers_id": LOS,
                    "meeting_user_id": self.mu["emil"],
                    "meeting_id": 1,
                    "weight": 1,
                }
            }
        )
        self.fill_box({"anna": "open", "bea": "open"})
        response = self.draw(2)
        self.assert_status_code(response, 200)
        drawn = response.json["results"][0][0]["drawn_meeting_user_ids"]
        self.assertEqual(self.speakers(), [self.mu["emil"], *drawn])
        self.assertEqual(self.entries(), {})

    def test_draw_more_than_in_the_box(self) -> None:
        self.manage()
        self.fill_box({"anna": "open", "carl": "women"})
        self.assert_status_code(self.draw(10), 200)
        self.assertEqual(len(self.speakers()), 2)
        self.assertEqual(self.entries(), {})

    def test_draw_quoted(self) -> None:
        self.manage()
        self.set_meeting({"gruene_speech_box_quoted": True})
        boxes = {
            "anna": "women",
            "bea": "women",
            "carl": "open",
            "dora": "open",
            "emil": "open",
        }
        self.fill_box(boxes)
        by_meeting_user = {self.mu[name]: box for name, box in boxes.items()}
        self.assert_status_code(self.draw(4), 200)
        self.assertEqual(
            [by_meeting_user[mu] for mu in self.speakers()],
            ["women", "open", "women", "open"],
        )
        self.assert_model_exists(
            f"list_of_speakers/{LOS}", {"gruene_speech_box_women_next": True}
        )
        # The box for women is empty, the draw goes on with the open box.
        self.assert_status_code(self.draw(1), 200)
        self.assertEqual(by_meeting_user[self.speakers()[-1]], "open")
        self.assertEqual(self.entries(), {})

    def test_draw_quoted_alternates_between_draws(self) -> None:
        self.manage()
        self.set_meeting({"gruene_speech_box_quoted": True})
        boxes = {"anna": "women", "bea": "women", "carl": "open", "emil": "open"}
        self.fill_box(boxes)
        by_meeting_user = {self.mu[name]: box for name, box in boxes.items()}
        for expected, women_next in [
            ("women", False),
            ("open", True),
            ("women", False),
        ]:
            self.assert_status_code(self.draw(1), 200)
            self.assertEqual(by_meeting_user[self.speakers()[-1]], expected)
            self.assert_model_exists(
                f"list_of_speakers/{LOS}", {"gruene_speech_box_women_next": women_next}
            )

    def test_draw_unquoted_takes_all_boxes(self) -> None:
        self.manage()
        self.fill_box({"anna": "women", "carl": "open"})
        self.assert_status_code(self.draw(2), 200)
        self.assertEqual(set(self.speakers()), {self.mu["anna"], self.mu["carl"]})

    def test_draw_empty(self) -> None:
        self.manage()
        self.assert_message(self.draw(1), 400, "The speech box is empty.")

    def test_draw_skips_absent_and_waiting(self) -> None:
        self.manage()
        self.set_meeting({"list_of_speakers_present_users_only": True})
        anna, emil = (
            self.get_model(f"meeting_user/{self.mu[name]}")["user_id"]
            for name in ("anna", "emil")
        )
        self.set_models(
            {
                "meeting/1": {"present_user_ids": [anna, emil]},
                "speaker/1": {
                    "list_of_speakers_id": LOS,
                    "meeting_user_id": self.mu["emil"],
                    "meeting_id": 1,
                    "weight": 1,
                },
            }
        )
        self.fill_box({"anna": "open", "carl": "open", "emil": "open"})
        response = self.draw(3)
        self.assert_status_code(response, 200)
        self.assertEqual(
            response.json["results"][0][0]["drawn_meeting_user_ids"], [self.mu["anna"]]
        )
        # Carl is absent, Emil already waits: both stay in the box.
        self.assertEqual(
            self.entries(), {self.mu["carl"]: "open", self.mu["emil"]: "open"}
        )

    def test_draw_nobody_can_speak(self) -> None:
        self.manage()
        self.set_meeting({"list_of_speakers_present_users_only": True})
        self.fill_box({"anna": "open"})
        self.assert_message(
            self.draw(1),
            400,
            "Nobody in the speech box can be put on the list of speakers now.",
        )

    def test_draw_closed_list(self) -> None:
        self.manage()
        self.set_models({f"list_of_speakers/{LOS}": {"closed": True}})
        self.fill_box({"anna": "open"})
        self.assert_status_code(self.draw(1), 200)
        self.assertEqual(self.speakers(), [self.mu["anna"]])

    def test_draw_no_permission(self) -> None:
        self.fill_box({"anna": "open"})
        self.assert_message(
            self.draw(1), 403, "Missing Permission: list_of_speakers.can_manage"
        )

    def test_draw_invalid_count(self) -> None:
        self.manage()
        self.fill_box({"anna": "open"})
        self.assert_status_code(self.draw(0), 400)

    # list_of_speakers.gruene_clear_speech_box

    def test_clear(self) -> None:
        self.manage()
        self.fill_box({"anna": "women", "carl": "open"})
        self.set_models(
            {f"list_of_speakers/{LOS}": {"gruene_speech_box_women_next": False}}
        )
        response = self.request("list_of_speakers.gruene_clear_speech_box", {"id": LOS})
        self.assert_status_code(response, 200)
        self.assertEqual(self.entries(), {})
        self.assert_model_exists(
            f"list_of_speakers/{LOS}", {"gruene_speech_box_women_next": True}
        )

    def test_clear_no_permission(self) -> None:
        self.fill_box({"anna": "open"})
        response = self.request("list_of_speakers.gruene_clear_speech_box", {"id": LOS})
        self.assert_message(
            response, 403, "Missing Permission: list_of_speakers.can_manage"
        )

    # Deleting

    def test_delete_list_of_speakers(self) -> None:
        self.set_organization_management_level(None)
        self.set_user_groups(1, [2])
        self.fill_box({"anna": "open"})
        self.assert_status_code(self.request("topic.delete", {"id": LOS}), 200)
        self.assert_model_not_exists("gruene_speech_box_entry/1")

    def test_delete_participant(self) -> None:
        self.set_user_groups(1, [2])
        self.fill_box({"anna": "open", "carl": "open"})
        response = self.request("meeting_user.delete", {"id": self.mu["anna"]})
        self.assert_status_code(response, 200)
        self.assertEqual(self.entries(), {self.mu["carl"]: "open"})

    # user.merge_together

    def account_id(self, name: str) -> int:
        return self.get_model(f"meeting_user/{self.mu[name]}")["user_id"]

    def test_merge_users_moves_entries_to_new_participant(self) -> None:
        self.set_organization_management_level(OrganizationManagementLevel.SUPERADMIN)
        target = self.create_user("zoe")
        self.fill_box({"anna": "women", "carl": "open"})
        response = self.request(
            "user.merge_together", {"id": target, "user_ids": [self.account_id("anna")]}
        )
        self.assert_status_code(response, 200)
        self.assertEqual(
            self.entries(),
            {self.meeting_user_id(target): "women", self.mu["carl"]: "open"},
        )

    def test_merge_users_moves_entries_to_participant(self) -> None:
        self.set_organization_management_level(OrganizationManagementLevel.SUPERADMIN)
        self.fill_box({"bea": "women", "carl": "open"})
        response = self.request(
            "user.merge_together",
            {"id": self.account_id("dora"), "user_ids": [self.account_id("bea")]},
        )
        self.assert_status_code(response, 200)
        self.assertEqual(
            self.entries(), {self.mu["dora"]: "women", self.mu["carl"]: "open"}
        )

    # meeting.update

    def test_meeting_settings(self) -> None:
        self.set_user_groups(1, [2])
        response = self.request(
            "meeting.update",
            {
                "id": 1,
                "gruene_speech_box_enabled": False,
                "gruene_speech_box_quoted": True,
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "meeting/1",
            {"gruene_speech_box_enabled": False, "gruene_speech_box_quoted": True},
        )
