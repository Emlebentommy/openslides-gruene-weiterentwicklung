# GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
from typing import Any

from openslides_backend.permissions.permissions import Permissions
from tests.system.action.base import BaseActionTestCase


class GrueneAssignmentBlockBase(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.create_meeting(4)
        # Wahlen 1-4 in Veranstaltung 1, Wahl 5 in Veranstaltung 4.
        for title in ["Sprecherin", "Sprecher*in", "Schatzmeister*in", "Beisitz"]:
            self.create_assignment(title, 1)
        self.create_assignment("Fremd", 4)

    def create_assignment(self, title: str, meeting_id: int, **data: Any) -> Any:
        response = self.request(
            "assignment.create", {"title": title, "meeting_id": meeting_id, **data}
        )
        self.assert_status_code(response, 200)
        return response

    def create_block(self, title: str = "Wahl Landesvorstand", **data: Any) -> Any:
        return self.request(
            "gruene_assignment_block.create",
            {"title": title, "meeting_id": 1, **data},
        )

    def set_block(self, block_id: int, assignment_ids: list[int]) -> Any:
        return self.request(
            "gruene_assignment_block.update",
            {"id": block_id, "assignment_ids": assignment_ids},
        )

    def assert_in_block(
        self, assignment_id: int, block_id: int | None, weight: int | None
    ) -> None:
        self.assert_model_exists(
            f"assignment/{assignment_id}",
            {
                "gruene_assignment_block_id": block_id,
                "gruene_assignment_block_weight": weight,
            },
        )


class GrueneAssignmentBlockTest(GrueneAssignmentBlockBase):
    def test_create(self) -> None:
        response = self.create_block("  Wahl Landesvorstand ")
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_assignment_block/1",
            {"title": "Wahl Landesvorstand", "meeting_id": 1, "assignment_ids": None},
        )
        self.assert_model_exists("meeting/1", {"gruene_assignment_block_ids": [1]})

    def test_create_empty_title(self) -> None:
        response = self.create_block("   ")
        self.assert_status_code(response, 400)
        self.assertEqual(response.json["message"], "An election block needs a title.")

    def test_create_with_assignments_not_allowed(self) -> None:
        response = self.create_block(assignment_ids=[1])
        self.assert_status_code(response, 400)

    def test_update_assignments_in_order(self) -> None:
        self.create_block()
        response = self.set_block(1, [3, 1, 2])
        self.assert_status_code(response, 200)
        self.assert_in_block(3, 1, 1)
        self.assert_in_block(1, 1, 2)
        self.assert_in_block(2, 1, 3)
        self.assert_in_block(4, None, None)
        self.assert_model_exists(
            "gruene_assignment_block/1", {"assignment_ids": [1, 2, 3]}
        )

    def test_update_order_and_remove(self) -> None:
        self.create_block()
        self.set_block(1, [1, 2, 3])
        response = self.set_block(1, [3, 1])
        self.assert_status_code(response, 200)
        self.assert_in_block(3, 1, 1)
        self.assert_in_block(1, 1, 2)
        self.assert_in_block(2, None, None)
        response = self.set_block(1, [])
        self.assert_status_code(response, 200)
        self.assert_in_block(1, None, None)
        self.assert_in_block(3, None, None)
        self.assert_model_exists("gruene_assignment_block/1", {"assignment_ids": None})

    def test_update_moves_from_other_block(self) -> None:
        self.create_block()
        self.create_block("Wahl Länderrat")
        self.set_block(1, [1, 2])
        response = self.set_block(2, [2, 4])
        self.assert_status_code(response, 200)
        self.assert_in_block(1, 1, 1)
        self.assert_in_block(2, 2, 1)
        self.assert_in_block(4, 2, 2)
        self.assert_model_exists("gruene_assignment_block/1", {"assignment_ids": [1]})

    def test_update_title(self) -> None:
        self.create_block()
        self.set_block(1, [1])
        response = self.request(
            "gruene_assignment_block.update", {"id": 1, "title": " Vorstand "}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_assignment_block/1", {"title": "Vorstand"})
        self.assert_in_block(1, 1, 1)
        response = self.request(
            "gruene_assignment_block.update", {"id": 1, "title": ""}
        )
        self.assert_status_code(response, 400)

    def test_update_assignment_of_other_meeting(self) -> None:
        self.create_block()
        response = self.set_block(1, [1, 5])
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"],
            "The election {{id}} does not belong to the meeting of the block.",
        )
        self.assertEqual(response.json["message_args"], {"id": 5})
        self.assert_in_block(1, None, None)

    def test_update_unknown_assignment(self) -> None:
        self.create_block()
        response = self.set_block(1, [42])
        self.assert_status_code(response, 400)

    def test_update_duplicate_assignment(self) -> None:
        self.create_block()
        response = self.set_block(1, [1, 1])
        self.assert_status_code(response, 400)

    def test_assignment_update_into_block_goes_last(self) -> None:
        self.create_block()
        self.set_block(1, [1, 2])
        response = self.request(
            "assignment.update", {"id": 4, "gruene_assignment_block_id": 1}
        )
        self.assert_status_code(response, 200)
        self.assert_in_block(4, 1, 3)

    def test_assignment_update_same_block_keeps_position(self) -> None:
        self.create_block()
        self.set_block(1, [1, 2])
        response = self.request(
            "assignment.update",
            {"id": 1, "gruene_assignment_block_id": 1, "title": "Sprecherin"},
        )
        self.assert_status_code(response, 200)
        self.assert_in_block(1, 1, 1)

    def test_assignment_update_out_of_block(self) -> None:
        self.create_block()
        self.set_block(1, [1, 2])
        response = self.request(
            "assignment.update", {"id": 1, "gruene_assignment_block_id": None}
        )
        self.assert_status_code(response, 200)
        self.assert_in_block(1, None, None)
        self.assert_model_exists("gruene_assignment_block/1", {"assignment_ids": [2]})

    def test_assignment_create_in_block(self) -> None:
        self.create_block()
        self.set_block(1, [2])
        self.create_assignment("Neu", 1, gruene_assignment_block_id=1)
        self.assert_in_block(6, 1, 2)
        self.assert_model_exists(
            "gruene_assignment_block/1", {"assignment_ids": [2, 6]}
        )

    def test_assignment_create_in_block_of_other_meeting(self) -> None:
        self.create_block()
        response = self.request(
            "assignment.create",
            {"title": "Fremd", "meeting_id": 4, "gruene_assignment_block_id": 1},
        )
        self.assert_status_code(response, 400)
        self.assert_model_not_exists("assignment/6")

    def test_delete_block(self) -> None:
        self.create_block()
        self.set_block(1, [1, 2])
        response = self.request("gruene_assignment_block.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_assignment_block/1")
        self.assert_model_exists("assignment/1", {"gruene_assignment_block_id": None})
        self.assert_model_exists("assignment/2", {"gruene_assignment_block_id": None})
        self.assert_model_exists("meeting/1", {"gruene_assignment_block_ids": None})

    def test_delete_assignment(self) -> None:
        self.create_block()
        self.set_block(1, [1, 2])
        response = self.request("assignment.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_assignment_block/1", {"assignment_ids": [2]})

    def test_delete_meeting(self) -> None:
        self.create_block()
        self.set_block(1, [1])
        response = self.request("meeting.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_assignment_block/1")

    def test_clone(self) -> None:
        self.set_models({"meeting/1": {"template_for_organization_id": 1}})
        self.set_user_groups(1, [2])
        self.create_block()
        self.set_block(1, [3, 1])
        response = self.request("meeting.clone", {"meeting_id": 1})
        self.assert_status_code(response, 200)
        meeting = self.get_model(f"meeting/{response.json['results'][0][0]['id']}")
        [block_id] = meeting["gruene_assignment_block_ids"]
        block = self.get_model(f"gruene_assignment_block/{block_id}")
        self.assertEqual(block["title"], "Wahl Landesvorstand")
        assignment_ids = block["assignment_ids"]
        self.assertEqual(len(assignment_ids), 2)
        self.assertTrue(set(assignment_ids).isdisjoint({1, 2, 3, 4}))
        by_title = {
            assignment["title"]: assignment
            for assignment in (
                self.get_model(f"assignment/{id_}") for id_ in assignment_ids
            )
        }
        self.assertEqual(
            by_title["Schatzmeister*in"]["gruene_assignment_block_weight"], 1
        )
        self.assertEqual(by_title["Sprecherin"]["gruene_assignment_block_weight"], 2)


class GrueneAssignmentBlockPermissionTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.block = {
            "gruene_assignment_block/1": {"title": "Vorstand", "meeting_id": 1}
        }

    def test_create_no_permission(self) -> None:
        self.base_permission_test(
            {}, "gruene_assignment_block.create", {"title": "Vorstand", "meeting_id": 1}
        )

    def test_create_permission(self) -> None:
        self.base_permission_test(
            {},
            "gruene_assignment_block.create",
            {"title": "Vorstand", "meeting_id": 1},
            Permissions.Assignment.CAN_MANAGE,
        )

    def test_create_can_see_is_not_enough(self) -> None:
        self.base_permission_test(
            {},
            "gruene_assignment_block.create",
            {"title": "Vorstand", "meeting_id": 1},
            Permissions.Assignment.CAN_SEE,
            fail=True,
        )

    def test_update_no_permission(self) -> None:
        self.base_permission_test(
            self.block, "gruene_assignment_block.update", {"id": 1, "title": "Neu"}
        )

    def test_update_permission(self) -> None:
        self.base_permission_test(
            self.block,
            "gruene_assignment_block.update",
            {"id": 1, "title": "Neu"},
            Permissions.Assignment.CAN_MANAGE,
        )

    def test_delete_no_permission(self) -> None:
        self.base_permission_test(
            self.block, "gruene_assignment_block.delete", {"id": 1}
        )

    def test_delete_permission(self) -> None:
        self.base_permission_test(
            self.block,
            "gruene_assignment_block.delete",
            {"id": 1},
            Permissions.Assignment.CAN_MANAGE,
        )

    def test_create_locked_meeting(self) -> None:
        self.base_permission_test(
            {},
            "gruene_assignment_block.create",
            {"title": "Vorstand", "meeting_id": 1},
            Permissions.Assignment.CAN_MANAGE,
            lock_meeting=True,
        )
