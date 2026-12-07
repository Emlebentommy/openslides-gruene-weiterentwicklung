"""GRUENE (Wunsch 2): Anträge durch Gremien."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from openslides_backend.permissions.permissions import Permissions
from tests.system.action.base import BaseActionTestCase

DATE = 1764979200  # 2025-12-06
BODY: dict[str, Any] = {
    "gruene_body_name": "Kreisvorstand KV Erfurt",
    "gruene_body_resolution_date": DATE,
    "gruene_body_contact": "vorstand@example.org, 0361 123456",
}


def stored(body: dict[str, Any]) -> dict[str, Any]:
    """The body fields as the datastore returns them."""
    date = body.get("gruene_body_resolution_date")
    return {
        **body,
        "gruene_body_resolution_date": (
            datetime.fromtimestamp(date, ZoneInfo("UTC")) if date else None
        ),
    }


class MotionGrueneBodyCreateTest(BaseActionTestCase):
    """A participant with motion.can_create submits a motion for a body."""

    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.user_id = self.create_user("antragstellerin")
        self.login(self.user_id)
        self.set_user_groups(self.user_id, [3])
        self.set_group_permissions(3, [Permissions.Motion.CAN_CREATE])
        self.meeting_user_id = self.get_model(f"user/{self.user_id}")[
            "meeting_user_ids"
        ][0]

    def create(self, **data: Any) -> Any:
        return self.request(
            "motion.create",
            {
                "title": "Antrag",
                "meeting_id": 1,
                "text": "<p>Text</p>",
                "submitter_meeting_user_ids": [self.meeting_user_id],
                **data,
            },
        )

    def test_create_natural_person(self) -> None:
        response = self.create()
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "motion/1",
            {
                "gruene_body_name": None,
                "gruene_body_resolution_date": None,
                "gruene_body_contact": None,
            },
        )

    def test_create_body(self) -> None:
        response = self.create(**BODY)
        self.assert_status_code(response, 200)
        self.assert_model_exists("motion/1", stored(BODY))
        self.assert_model_exists(
            "motion_submitter/1",
            {"motion_id": 1, "meeting_user_id": self.meeting_user_id},
        )

    def test_create_body_amendment(self) -> None:
        self.create_motion(1, 5)
        self.set_group_permissions(3, [Permissions.Motion.CAN_CREATE_AMENDMENTS])
        response = self.create(lead_motion_id=5, **BODY)
        self.assert_status_code(response, 200)
        self.assert_model_exists("motion/6", {"lead_motion_id": 5, **stored(BODY)})

    def test_create_body_strips_texts(self) -> None:
        response = self.create(
            **{
                **BODY,
                "gruene_body_name": "  Kreisvorstand KV Erfurt ",
                "gruene_body_contact": " vorstand@example.org\n",
            }
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "motion/1",
            {
                "gruene_body_name": "Kreisvorstand KV Erfurt",
                "gruene_body_contact": "vorstand@example.org",
            },
        )

    def test_create_body_without_date(self) -> None:
        response = self.create(
            **{**BODY, "gruene_body_resolution_date": None},
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            "A motion by a body needs the date of the resolution.",
            response.json["message"],
        )
        self.assert_model_not_exists("motion/1")

    def test_create_body_without_contact(self) -> None:
        response = self.create(**{**BODY, "gruene_body_contact": "  "})
        self.assert_status_code(response, 400)
        self.assertEqual(
            "A motion by a body needs contact details for questions.",
            response.json["message"],
        )

    def test_create_body_name_only(self) -> None:
        response = self.create(gruene_body_name="Kreisvorstand")
        self.assert_status_code(response, 400)
        self.assertEqual(
            "A motion by a body needs the date of the resolution and contact details for questions.",
            response.json["message"],
        )

    def test_create_without_body_name_drops_details(self) -> None:
        response = self.create(**{**BODY, "gruene_body_name": " "})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "motion/1",
            {
                "gruene_body_name": None,
                "gruene_body_resolution_date": None,
                "gruene_body_contact": None,
            },
        )

    def test_create_body_name_too_long(self) -> None:
        response = self.create(**{**BODY, "gruene_body_name": "x" * 257})
        self.assert_status_code(response, 400)
        self.assert_model_not_exists("motion/1")

    def test_create_body_no_permission(self) -> None:
        self.set_group_permissions(3, [])
        response = self.create(**BODY)
        self.assert_status_code(response, 403)
        self.assert_model_not_exists("motion/1")


class MotionGrueneBodyUpdateTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.create_motion(1, 111, motion_data=stored(BODY))
        self.user_id = self.create_user("antragstellerin")
        self.set_user_groups(self.user_id, [3])
        meeting_user_id = self.get_model(f"user/{self.user_id}")["meeting_user_ids"][0]
        self.set_models(
            {
                "motion_state/1": {"allow_submitter_edit": True},
                "motion_submitter/1": {
                    "meeting_id": 1,
                    "motion_id": 111,
                    "meeting_user_id": meeting_user_id,
                },
            }
        )

    def test_update_by_submitter(self) -> None:
        self.login(self.user_id)
        response = self.request(
            "motion.update",
            {
                "id": 111,
                "gruene_body_name": "Landesvorstand",
                "gruene_body_resolution_date": DATE + 86400,
                "gruene_body_contact": "lv@example.org",
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "motion/111",
            stored(
                {
                    "gruene_body_name": "Landesvorstand",
                    "gruene_body_resolution_date": DATE + 86400,
                    "gruene_body_contact": "lv@example.org",
                }
            ),
        )
        self.assert_history_information("motion/111", ["Motion updated"])

    def test_update_by_submitter_not_allowed_in_state(self) -> None:
        self.set_models({"motion_state/1": {"allow_submitter_edit": False}})
        self.login(self.user_id)
        response = self.request(
            "motion.update", {"id": 111, "gruene_body_contact": "lv@example.org"}
        )
        self.assert_status_code(response, 403)
        self.assertEqual(
            "You are not allowed to perform action motion.update. Forbidden fields: gruene_body_contact",
            response.json["message"],
        )

    def test_update_by_metadata_manager_forbidden(self) -> None:
        other_id = self.create_user("metadaten")
        self.set_user_groups(other_id, [3])
        self.set_group_permissions(3, [Permissions.Motion.CAN_MANAGE_METADATA])
        self.login(other_id)
        response = self.request(
            "motion.update", {"id": 111, "gruene_body_name": "Landesvorstand"}
        )
        self.assert_status_code(response, 403)
        self.assertEqual(
            "You are not allowed to perform action motion.update. Forbidden fields: gruene_body_name",
            response.json["message"],
        )

    def test_update_by_manager(self) -> None:
        response = self.request(
            "motion.update", {"id": 111, "gruene_body_contact": "lv@example.org"}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "motion/111",
            {
                "gruene_body_name": BODY["gruene_body_name"],
                "gruene_body_contact": "lv@example.org",
            },
        )

    def test_update_remove_body(self) -> None:
        response = self.request("motion.update", {"id": 111, "gruene_body_name": ""})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "motion/111",
            {
                "gruene_body_name": None,
                "gruene_body_resolution_date": None,
                "gruene_body_contact": None,
            },
        )

    def test_update_clear_contact_of_body(self) -> None:
        response = self.request("motion.update", {"id": 111, "gruene_body_contact": ""})
        self.assert_status_code(response, 400)
        self.assertEqual(
            "A motion by a body needs contact details for questions.",
            response.json["message"],
        )
        self.assert_model_exists(
            "motion/111", {"gruene_body_contact": BODY["gruene_body_contact"]}
        )

    def test_update_body_for_natural_person(self) -> None:
        self.create_motion(1, 112)
        response = self.request("motion.update", {"id": 112, **BODY})
        self.assert_status_code(response, 200)
        self.assert_model_exists("motion/112", stored(BODY))

    def test_update_details_without_body_are_ignored(self) -> None:
        self.create_motion(1, 112)
        response = self.request(
            "motion.update", {"id": 112, "gruene_body_contact": "lv@example.org"}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("motion/112", {"gruene_body_contact": None})


class MotionGrueneBodyForwardTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.create_meeting(4)
        self.set_user_groups(1, [1, 4])
        self.create_motion(
            1,
            12,
            motion_data={**stored(BODY), "additional_submitter": "Ortsverband Mitte"},
        )
        self.set_models(
            {
                "motion_state/1": {"allow_motion_forwarding": True},
                "committee/60": {
                    "name": "committee_forwarder",
                    "forward_to_committee_ids": [63],
                },
                "committee/63": {"name": "committee_receiver"},
                "user/1": {"first_name": "Rita", "last_name": "Rednerin"},
                "motion_submitter/1": {
                    "meeting_user_id": 1,
                    "motion_id": 12,
                    "meeting_id": 1,
                },
            }
        )

    def forward(self, **data: Any) -> int:
        response = self.request(
            "motion.create_forwarded",
            {
                "title": "Antrag",
                "meeting_id": 4,
                "origin_id": 12,
                "text": "<p>Text</p>",
                **data,
            },
        )
        self.assert_status_code(response, 200)
        return response.json["results"][0][0]["id"]

    def test_forward_with_original_submitter_keeps_body(self) -> None:
        motion_id = self.forward(use_original_submitter=True)
        self.assert_model_exists(
            f"motion/{motion_id}",
            {
                **stored(BODY),
                "additional_submitter": "Ortsverband Mitte",
                "submitter_ids": None,
            },
        )

    def test_forward_with_original_submitter_natural_person(self) -> None:
        self.set_models(
            {
                "motion/12": {
                    "gruene_body_name": None,
                    "gruene_body_resolution_date": None,
                    "gruene_body_contact": None,
                }
            }
        )
        motion_id = self.forward(use_original_submitter=True)
        self.assert_model_exists(
            f"motion/{motion_id}",
            {
                "gruene_body_name": None,
                "additional_submitter": "Rita Rednerin, Ortsverband Mitte",
            },
        )

    def test_forward_without_original_submitter(self) -> None:
        motion_id = self.forward()
        self.assert_model_exists(
            f"motion/{motion_id}",
            {
                "gruene_body_name": None,
                "gruene_body_contact": None,
                "additional_submitter": "committee_forwarder",
            },
        )
