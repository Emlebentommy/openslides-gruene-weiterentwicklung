# GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
from typing import Any

from openslides_backend.permissions.permissions import Permissions
from openslides_backend.shared.filters import FilterOperator
from tests.system.action.base import BaseActionTestCase
from tests.system.action.gruene_sherpa_rule.sherpa_fixture import sherpa_fixture


class GrueneSherpaAccountTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.enterContext(sherpa_fixture())
        self.create_meeting()
        self.set_models(
            {
                "gender/1": {"name": "male"},
                "gender/2": {"name": "female"},
                "gender/3": {"name": "diverse"},
            }
        )

    def message(self, response: Any) -> str:
        """The error message with its arguments filled in, as the client shows it."""
        message = response.json["message"]
        for key, value in (response.json.get("message_args") or {}).items():
            message = message.replace("{{" + key + "}}", str(value))
        return message

    def account(self, name: str) -> dict[str, Any]:
        response = self.request(
            "user.gruene_sherpa_account", {"meeting_id": 1, "gruenes_netz_name": name}
        )
        self.assert_status_code(response, 200)
        return response.json["results"][0][0]

    def user_ids(self) -> set[int]:
        return set(
            self.datastore.filter(
                "user", FilterOperator("id", ">", 0), ["id"], lock_result=False
            )
        )

    def test_creates_account(self) -> None:
        before = self.user_ids()
        # Case and spaces around the name do not matter.
        result = self.account("  Clara.Conrad ")
        (user_id,) = self.user_ids() - before
        self.assertEqual(
            result,
            {
                "id": user_id,
                "created": True,
                "username": "clara.conrad",
                "first_name": "Clara",
                "last_name": "Conrad",
                "email": "clara.conrad@example.org",
                "member_number": "1003",
            },
        )
        self.assert_model_exists(
            f"user/{user_id}",
            {
                "username": "clara.conrad",
                "saml_id": "sso-clara",
                "member_number": "1003",
                "gender_id": 2,
                "is_active": True,
                "is_physical_person": True,
                # The wizard adds the account to the meeting afterwards.
                "meeting_ids": None,
                "meeting_user_ids": None,
            },
        )

    def test_name_with_space_and_incomplete_data(self) -> None:
        # Emil's GrünesNetz name contains a space, his email is invalid and
        # his gender is "none".
        result = self.account("emil ernst")
        self.assertEqual(result["username"], "EmilErnst")
        self.assertIsNone(result["email"])
        self.assert_model_exists(
            f"user/{result['id']}",
            {"saml_id": "sso-emil", "email": None, "gender_id": None},
        )

    def test_username_taken(self) -> None:
        self.create_user("clara.conrad")
        result = self.account("clara.conrad")
        self.assertTrue(result["created"])
        self.assertNotEqual(result["username"], "clara.conrad")
        self.assertTrue(result["username"].startswith("clara.conrad"))

    def test_existing_account_by_saml_id(self) -> None:
        user_id = self.create_user("clara")
        self.set_models(
            {
                f"user/{user_id}": {
                    "saml_id": "sso-clara",
                    "first_name": "Clara",
                    "last_name": "",
                    "email": None,
                }
            }
        )
        before = self.user_ids()
        result = self.account("clara.conrad")
        self.assertEqual(self.user_ids(), before)
        self.assertEqual(
            result,
            {
                "id": user_id,
                "created": False,
                "username": "clara",
                "first_name": "Clara",
                "last_name": "Conrad",
                "email": "clara.conrad@example.org",
                "member_number": "1003",
            },
        )
        # Only empty fields are filled in.
        self.assert_model_exists(
            f"user/{user_id}",
            {
                "username": "clara",
                "last_name": "Conrad",
                "email": "clara.conrad@example.org",
                "member_number": "1003",
                "gender_id": 2,
            },
        )

    def test_existing_account_keeps_its_data(self) -> None:
        user_id = self.create_user("clara")
        self.set_models(
            {
                f"user/{user_id}": {
                    "saml_id": "sso-clara",
                    "first_name": "Clara Maria",
                    "last_name": "Conrad-Neu",
                    "email": "clara@example.com",
                    "member_number": "A-1003",
                }
            }
        )
        result = self.account("clara.conrad")
        self.assertEqual(result["first_name"], "Clara Maria")
        self.assert_model_exists(
            f"user/{user_id}",
            {
                "first_name": "Clara Maria",
                "last_name": "Conrad-Neu",
                "email": "clara@example.com",
                "member_number": "A-1003",
            },
        )

    def test_existing_account_by_member_number(self) -> None:
        user_id = self.create_user("clara")
        self.set_models({f"user/{user_id}": {"member_number": "1003"}})
        result = self.account("clara.conrad")
        self.assertEqual((result["id"], result["created"]), (user_id, False))
        # The SSO-ID is not set on an existing account.
        self.assert_model_exists(f"user/{user_id}", {"saml_id": None})

    def test_existing_account_with_sso_id_as_member_number(self) -> None:
        # In the live system, the member number field may hold the SSO-ID.
        user_id = self.create_user("clara")
        self.set_models({f"user/{user_id}": {"member_number": "sso-clara"}})
        result = self.account("clara.conrad")
        self.assertEqual((result["id"], result["created"]), (user_id, False))
        self.assert_model_exists(f"user/{user_id}", {"member_number": "sso-clara"})

    def test_member_number_of_another_account(self) -> None:
        clara = self.create_user("clara")
        other = self.create_user("other")
        self.set_models(
            {
                f"user/{clara}": {"saml_id": "sso-clara"},
                f"user/{other}": {"member_number": "1003"},
            }
        )
        result = self.account("clara.conrad")
        self.assertEqual(result["id"], clara)
        # The member number stays with the other account.
        self.assert_model_exists(f"user/{clara}", {"member_number": None})

    def test_unknown_name(self) -> None:
        response = self.request(
            "user.gruene_sherpa_account",
            {"meeting_id": 1, "gruenes_netz_name": "clara"},
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "There is no member with the GrünesNetz name clara.",
        )

    def test_empty_name(self) -> None:
        response = self.request(
            "user.gruene_sherpa_account", {"meeting_id": 1, "gruenes_netz_name": ""}
        )
        self.assert_status_code(response, 400)

    def test_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            response = self.request(
                "user.gruene_sherpa_account",
                {"meeting_id": 1, "gruenes_netz_name": "clara.conrad"},
            )
        self.assert_status_code(response, 400)
        self.assertEqual(self.message(response), "Sherpa is not connected.")

    def test_no_permission(self) -> None:
        self.base_permission_test(
            {},
            "user.gruene_sherpa_account",
            {"meeting_id": 1, "gruenes_netz_name": "clara.conrad"},
        )

    def test_permission(self) -> None:
        self.base_permission_test(
            {},
            "user.gruene_sherpa_account",
            {"meeting_id": 1, "gruenes_netz_name": "clara.conrad"},
            Permissions.User.CAN_MANAGE,
        )

    def test_archived_meeting(self) -> None:
        self.set_models({"meeting/1": {"is_active_in_organization_id": None}})
        response = self.request(
            "user.gruene_sherpa_account",
            {"meeting_id": 1, "gruenes_netz_name": "clara.conrad"},
        )
        self.assert_status_code(response, 400)
        self.assertIn("is archived", response.json["message"])
