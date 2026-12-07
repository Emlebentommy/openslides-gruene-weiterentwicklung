"""GRUENE: Interaktiver Projektor (Wunsch 7).

projector/gruene_interactive lets viewers zoom and scroll the content in their
own view of the projector. projector/gruene_interactive_reset resets these own
views on every new projection.
"""

from typing import Any

from openslides_backend.permissions.permissions import Permissions
from tests.system.action.base import BaseActionTestCase


class ProjectorGrueneInteractive(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()

    def test_create_default_off(self) -> None:
        response = self.request("projector.create", {"name": "Saal", "meeting_id": 1})
        self.assert_status_code(response, 200)
        projector_id = response.json["results"][0][0]["id"]
        self.assert_model_exists(
            f"projector/{projector_id}",
            {"gruene_interactive": False, "gruene_interactive_reset": False},
        )

    def test_create_interactive(self) -> None:
        response = self.request(
            "projector.create",
            {
                "name": "Saal",
                "meeting_id": 1,
                "gruene_interactive": True,
                "gruene_interactive_reset": True,
            },
        )
        self.assert_status_code(response, 200)
        projector_id = response.json["results"][0][0]["id"]
        self.assert_model_exists(
            f"projector/{projector_id}",
            {"gruene_interactive": True, "gruene_interactive_reset": True},
        )

    def test_update_switch_on_and_off(self) -> None:
        response = self.request(
            "projector.update",
            {"id": 1, "gruene_interactive": True, "gruene_interactive_reset": True},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "projector/1",
            {"gruene_interactive": True, "gruene_interactive_reset": True},
        )

        response = self.request(
            "projector.update", {"id": 1, "gruene_interactive": False}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "projector/1",
            {"gruene_interactive": False, "gruene_interactive_reset": True},
        )

    def test_update_reference_projector(self) -> None:
        # The reference projector is the one the autopilot shows.
        self.assert_model_exists(
            "projector/1", {"used_as_reference_projector_meeting_id": 1}
        )
        response = self.request(
            "projector.update", {"id": 1, "gruene_interactive": True}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("projector/1", {"gruene_interactive": True})

    def test_update_no_permissions(self) -> None:
        self.base_permission_test(
            {}, "projector.update", {"id": 1, "gruene_interactive": True}
        )

    def test_update_permissions(self) -> None:
        self.base_permission_test(
            {},
            "projector.update",
            {"id": 1, "gruene_interactive": True},
            Permissions.Projector.CAN_MANAGE,
        )

    def test_create_no_permissions(self) -> None:
        payload: dict[str, Any] = {
            "name": "Saal",
            "meeting_id": 1,
            "gruene_interactive": True,
        }
        self.base_permission_test({}, "projector.create", payload)
