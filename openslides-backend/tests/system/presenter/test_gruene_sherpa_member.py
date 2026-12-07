# GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
from openslides_backend.permissions.permissions import Permissions
from openslides_backend.shared.filters import FilterOperator
from tests.system.action.gruene_sherpa_rule.sherpa_fixture import sherpa_fixture

from .base import BasePresenterTestCase

ANNA = {
    "gruenes_netz_name": "anna.arndt",
    "first_name": "Anna",
    "last_name": "Arndt",
    "email": "anna.arndt@example.org",
    "member_number": "1001",
}


class GrueneSherpaMemberPresenterTest(BasePresenterTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.enterContext(sherpa_fixture())
        self.create_meeting()

    def lookup(self, name: str | None) -> tuple[int, dict]:
        data: dict = {"meeting_id": 1}
        if name is not None:
            data["gruenes_netz_name"] = name
        return self.request("gruene_sherpa_member", data)

    def as_user_manager(self, permission: bool = True) -> None:
        self.user_id = self.create_user("manager", [3])
        if permission:
            self.set_group_permissions(3, [Permissions.User.CAN_MANAGE])
        self.login(self.user_id)

    def test_available(self) -> None:
        self.assertEqual(self.lookup(None), (200, {"available": True}))
        self.assertEqual(self.lookup("  "), (200, {"available": True}))

    def test_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            self.assertEqual(self.lookup("anna.arndt"), (200, {"available": False}))

    def test_member_without_account(self) -> None:
        users = self.datastore.filter(
            "user", FilterOperator("id", ">", 0), ["id"], lock_result=False
        )
        status, data = self.lookup("Anna.Arndt")
        self.assertEqual(status, 200)
        self.assertEqual(data, {"available": True, "found": True, "member": ANNA})
        # The lookup does not create an account.
        self.assertEqual(
            self.datastore.filter(
                "user", FilterOperator("id", ">", 0), ["id"], lock_result=False
            ),
            users,
        )

    def test_member_with_account(self) -> None:
        user_id = self.create_user("anna")
        self.set_models(
            {
                f"user/{user_id}": {
                    "saml_id": "sso-anna",
                    "first_name": "Anna",
                    "last_name": "Arndt-Neu",
                }
            }
        )
        status, data = self.lookup("anna.arndt")
        self.assertEqual(status, 200)
        self.assertEqual(data["member"], ANNA)
        self.assertEqual(
            data["user"],
            {
                "id": user_id,
                "username": "anna",
                "first_name": "Anna",
                "last_name": "Arndt-Neu",
                "email": None,
                "member_number": None,
                "in_meeting": False,
            },
        )

    def test_member_in_meeting(self) -> None:
        user_id = self.create_user("anna", [1])
        self.set_models({f"user/{user_id}": {"member_number": "1001"}})
        status, data = self.lookup("anna.arndt")
        self.assertEqual(status, 200)
        self.assertEqual(data["user"]["id"], user_id)
        self.assertTrue(data["user"]["in_meeting"])

    def test_not_found(self) -> None:
        self.assertEqual(
            self.lookup("nobody"), (200, {"available": True, "found": False})
        )
        # Only the full name counts.
        self.assertEqual(
            self.lookup("anna"), (200, {"available": True, "found": False})
        )

    def test_permission(self) -> None:
        self.as_user_manager()
        status, data = self.lookup("anna.arndt")
        self.assertEqual(status, 200)
        self.assertTrue(data["found"])

    def test_no_permission(self) -> None:
        self.as_user_manager(permission=False)
        status, data = self.lookup("anna.arndt")
        self.assertEqual(status, 403)
        self.assertIn("Missing permission: user.can_manage", data["message"])
