# GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
from typing import Any

from openslides_backend.permissions.management_levels import OrganizationManagementLevel
from tests.system.action.gruene_sherpa_rule.sherpa_fixture import sherpa_fixture

from .base import BasePresenterTestCase

SPRECHER = "bag-europa-sprecher"
VORSTAND = "kv-jena-vorstand"


class GrueneSherpaCommitteePresenterTest(BasePresenterTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.enterContext(sherpa_fixture())
        self.set_models(
            {
                "committee/1": {"organization_id": 1, "name": "BAG Europa"},
                "committee/2": {"organization_id": 1, "name": "Anderes Gremium"},
            }
        )

    def preview(self, data: dict[str, Any]) -> dict[str, Any]:
        status, result = self.request("gruene_sherpa_committee", data)
        self.assertEqual(status, 200, result)
        return result

    def login_as_new_user(
        self,
        committee_ids: list[int] = [],
        level: OrganizationManagementLevel | None = None,
    ) -> None:
        # Set the rights before the login: the login writes the user.
        user_id = self.create_user("manager", organization_management_level=level)
        if committee_ids:
            self.set_committee_management_level(committee_ids, user_id)
        self.login(user_id)

    def test_roles(self) -> None:
        manual = self.create_user("manual", committee_management_ids=[1])
        clara = self.create_user("clara")
        self.set_models({f"user/{clara}": {"saml_id": "sso-clara"}})
        result = self.preview({"committee_id": 1, "roles": [SPRECHER, VORSTAND]})
        self.assertEqual(
            result,
            {
                "available": True,
                "members": 3,
                "created": 2,
                "added": 1,
                "removed": 0,
                "unchanged": 0,
                "persons": [
                    {
                        "member_number": "1003",
                        "name": "Clara Conrad",
                        "status": "added",
                        "user_id": clara,
                    },
                    {"member_number": "1004", "name": "Dana Dorn", "status": "created"},
                    {
                        "member_number": "1005",
                        "name": "Emil Ernst",
                        "status": "created",
                    },
                ],
                "removed_persons": [],
            },
        )
        # The preview changes nothing.
        self.assert_model_exists(
            "committee/1",
            {"manager_ids": [manual], "gruene_sherpa_manager_roles": None},
        )

    def test_stored_roles_and_removed(self) -> None:
        dana = self.create_user("dana")
        emil = self.create_user("emil")
        clara = self.create_user("clara")
        self.set_models(
            {
                f"user/{dana}": {
                    "member_number": "1004",
                    "first_name": "Dana",
                    "last_name": "Dorn",
                },
                f"user/{emil}": {"saml_id": "sso-emil"},
                f"user/{clara}": {"saml_id": "sso-clara"},
                "committee/1": {
                    "manager_ids": [dana, emil, clara],
                    "gruene_sherpa_manager_roles": [SPRECHER, VORSTAND],
                    "gruene_sherpa_manager_ids": [dana, emil],
                },
            }
        )
        result = self.preview({"committee_id": 1})
        self.assertEqual(
            [(p["name"], p["status"]) for p in result["persons"]],
            [
                ("Clara Conrad", "admin"),
                ("Dana Dorn", "admin"),
                ("Emil Ernst", "admin"),
            ],
        )
        self.assertEqual((result["unchanged"], result["removed"]), (3, 0))

        result = self.preview({"committee_id": 1, "roles": [SPRECHER]})
        self.assertEqual(
            result["removed_persons"],
            [{"user_id": dana, "name": "Dana Dorn"}, {"user_id": emil, "name": "emil"}],
        )
        # Clara was set by hand and stays in any case.
        self.assertEqual((result["unchanged"], result["removed"]), (1, 2))

    def test_catalog(self) -> None:
        result = self.preview({"catalog": True})
        self.assertIn(
            {
                "key": "bag-europa-sprecher",
                "name": "Sprecher*innen BAG Europa",
                "category": "Arbeitsgemeinschaften",
            },
            result["roles"],
        )
        self.assertEqual(result["persons"], [])
        self.assertNotIn("roles", self.preview({"committee_id": 1}))

    def test_new_committee(self) -> None:
        result = self.preview({"roles": [SPRECHER]})
        self.assertEqual(
            result["persons"],
            [{"member_number": "1003", "name": "Clara Conrad", "status": "created"}],
        )

    def test_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            result = self.preview({"committee_id": 1, "catalog": True})
        self.assertEqual(result, {"available": False})

    def test_permission_committee_manager(self) -> None:
        self.login_as_new_user([1])
        self.preview({"committee_id": 1, "roles": [SPRECHER]})
        # Committee admins may prepare new committees.
        self.preview({"roles": [SPRECHER], "catalog": True})
        status, result = self.request(
            "gruene_sherpa_committee", {"committee_id": 2, "roles": [SPRECHER]}
        )
        self.assertEqual(status, 403)
        self.assertIn(
            "CommitteeManagementLevel can_manage in committee 2", result["message"]
        )

    def test_permission_organization_manager(self) -> None:
        self.login_as_new_user(
            level=OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION
        )
        self.preview({"committee_id": 2, "roles": [SPRECHER]})

    def test_no_permission(self) -> None:
        self.login_as_new_user(level=OrganizationManagementLevel.CAN_MANAGE_USERS)
        for data in [{"committee_id": 1}, {"catalog": True}]:
            status, result = self.request("gruene_sherpa_committee", data)
            self.assertEqual(status, 403)
