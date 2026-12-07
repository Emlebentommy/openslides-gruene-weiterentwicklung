# GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
from typing import Any

from openslides_backend.permissions.management_levels import OrganizationManagementLevel
from openslides_backend.shared.filters import FilterOperator
from openslides_backend.shared.util import ONE_ORGANIZATION_FQID
from tests.system.action.base import BaseActionTestCase
from tests.system.action.gruene_sherpa_rule.sherpa_fixture import sherpa_fixture

# Clara has the role "bag-europa-sprecher", Dana and Emil "kv-jena-vorstand".
SPRECHER = "bag-europa-sprecher"
VORSTAND = "kv-jena-vorstand"


class GrueneSherpaCommitteeBase(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.enterContext(sherpa_fixture())
        self.create_committee()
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

    def sync(
        self, roles: list[str] | None = None, internal: bool = False
    ) -> dict[str, Any]:
        data: dict[str, Any] = {"id": 1}
        if roles is not None:
            data["gruene_sherpa_manager_roles"] = roles
        response = self.request("committee.gruene_sherpa_sync", data, internal=internal)
        self.assert_status_code(response, 200)
        return response.json["results"][0][0]

    def account_id(self, username: str) -> int:
        users = self.datastore.filter(
            "user", FilterOperator("username", "=", username), ["id"], lock_result=False
        )
        assert len(users) == 1, f"user {username} not found"
        return next(iter(users))

    def admins(self) -> tuple[list[int], list[int]]:
        committee = self.get_model("committee/1")
        return (
            sorted(committee.get("manager_ids") or []),
            sorted(committee.get("gruene_sherpa_manager_ids") or []),
        )


class GrueneSherpaCommitteeSyncTest(GrueneSherpaCommitteeBase):
    def test_sync_creates_accounts(self) -> None:
        result = self.sync([SPRECHER, VORSTAND])
        self.assertEqual(
            result,
            {
                "id": 1,
                "members": 3,
                "created": 3,
                "added": 0,
                "removed": 0,
                "unchanged": 0,
            },
        )
        clara = self.account_id("clara.conrad")
        dana = self.account_id("DanaDorn")
        emil = self.account_id("EmilErnst")
        self.assertEqual(self.admins(), (sorted([clara, dana, emil]),) * 2)
        committee = self.get_model("committee/1")
        self.assertEqual(committee["gruene_sherpa_manager_roles"], [SPRECHER, VORSTAND])
        self.assertIsNotNone(committee.get("gruene_sherpa_synced_at"))
        self.assert_model_exists(
            f"user/{clara}",
            {
                "first_name": "Clara",
                "last_name": "Conrad",
                "email": "clara.conrad@example.org",
                "gender_id": 2,
                "member_number": "1003",
                "saml_id": "sso-clara",
                "is_active": True,
                "committee_management_ids": [1],
                "meeting_ids": None,
            },
        )
        # Dana has no SSO-ID, Emil no valid email and no gender.
        self.assert_model_exists(
            f"user/{dana}",
            {"member_number": "1004", "saml_id": None, "gender_id": 3},
        )
        self.assert_model_exists(
            f"user/{emil}", {"email": None, "gender_id": None, "saml_id": "sso-emil"}
        )

    def test_sync_existing_accounts(self) -> None:
        clara = self.create_user("clara")
        dana = self.create_user("dana")
        self.set_models(
            {
                f"user/{clara}": {"saml_id": "sso-clara", "last_name": "Conrad-Neu"},
                # Dana has no SSO-ID, her account is found by member number.
                f"user/{dana}": {"member_number": "1004"},
            }
        )
        result = self.sync([SPRECHER, VORSTAND])
        self.assertEqual(
            (result["members"], result["created"], result["added"]), (3, 1, 2)
        )
        emil = self.account_id("EmilErnst")
        self.assertEqual(self.admins(), (sorted([clara, dana, emil]),) * 2)
        # Empty fields are filled, others stay.
        self.assert_model_exists(
            f"user/{clara}",
            {
                "username": "clara",
                "first_name": "Clara",
                "last_name": "Conrad-Neu",
                "member_number": "1003",
            },
        )
        self.assert_model_exists(f"user/{dana}", {"first_name": "Dana", "gender_id": 3})

    def test_manual_admins_stay(self) -> None:
        manual = self.create_user("manual", committee_management_ids=[1])
        self.sync([SPRECHER])
        clara = self.account_id("clara.conrad")
        self.assertEqual(self.admins(), (sorted([manual, clara]), [clara]))

        result = self.sync([])
        self.assertEqual(
            result,
            {
                "id": 1,
                "members": 0,
                "created": 0,
                "added": 0,
                "removed": 1,
                "unchanged": 0,
            },
        )
        self.assertEqual(self.admins(), ([manual], []))
        self.assert_model_exists("committee/1", {"gruene_sherpa_manager_roles": []})
        # Accounts are never deleted.
        self.assert_model_exists(f"user/{clara}", {"committee_management_ids": None})

    def test_role_lost(self) -> None:
        self.sync([SPRECHER, VORSTAND])
        result = self.sync([SPRECHER])
        self.assertEqual(
            (result["members"], result["removed"], result["unchanged"]), (1, 2, 1)
        )
        clara = self.account_id("clara.conrad")
        self.assertEqual(self.admins(), ([clara], [clara]))
        self.assert_model_exists(
            f"user/{self.account_id('DanaDorn')}", {"committee_management_ids": None}
        )

    def test_manual_admin_with_role_stays_manual(self) -> None:
        clara = self.create_user("clara", committee_management_ids=[1])
        self.set_models({f"user/{clara}": {"saml_id": "sso-clara"}})
        result = self.sync([SPRECHER])
        self.assertEqual(
            (result["added"], result["unchanged"], result["created"]), (0, 1, 0)
        )
        self.assertEqual(self.admins(), ([clara], []))
        self.sync([])
        self.assertEqual(self.admins(), ([clara], []))

    def test_admin_removed_by_hand_comes_back(self) -> None:
        manual = self.create_user("manual", committee_management_ids=[1])
        self.sync([SPRECHER])
        clara = self.account_id("clara.conrad")
        response = self.request("committee.update", {"id": 1, "manager_ids": [manual]})
        self.assert_status_code(response, 200)
        self.assertEqual(self.admins(), ([manual], [clara]))
        # Without roles in the payload, the stored roles are used.
        result = self.sync()
        self.assertEqual((result["added"], result["removed"]), (1, 0))
        self.assertEqual(self.admins(), (sorted([manual, clara]), [clara]))

    def test_update_and_sync_in_one_request(self) -> None:
        manual = self.create_user("manual")
        response = self.request_json(
            [
                {
                    "action": "committee.update",
                    "data": [{"id": 1, "manager_ids": [manual]}],
                },
                {
                    "action": "committee.gruene_sherpa_sync",
                    "data": [{"id": 1, "gruene_sherpa_manager_roles": [SPRECHER]}],
                },
            ]
        )
        self.assert_status_code(response, 200)
        clara = self.account_id("clara.conrad")
        self.assertEqual(self.admins(), (sorted([manual, clara]), [clara]))

    def test_sync_internal(self) -> None:
        self.set_models({"committee/1": {"gruene_sherpa_manager_roles": [VORSTAND]}})
        self.set_organization_management_level(None)
        result = self.sync(internal=True)
        self.assertEqual((result["members"], result["created"]), (2, 2))

    def test_unknown_role(self) -> None:
        for role in ["bag-mars", "lv-th"]:
            response = self.request(
                "committee.gruene_sherpa_sync",
                {"id": 1, "gruene_sherpa_manager_roles": [SPRECHER, role]},
            )
            self.assert_status_code(response, 400)
            self.assertEqual(
                self.message(response), f"The Sherpa role {role} does not exist."
            )
        self.assert_model_exists("committee/1", {"gruene_sherpa_manager_roles": None})

    def test_duplicate_roles(self) -> None:
        response = self.request(
            "committee.gruene_sherpa_sync",
            {"id": 1, "gruene_sherpa_manager_roles": [SPRECHER, SPRECHER]},
        )
        self.assert_status_code(response, 400)
        self.assertIn("must contain unique items", response.json["message"])

    def test_without_sherpa(self) -> None:
        self.sync([SPRECHER])
        clara = self.account_id("clara.conrad")
        with sherpa_fixture(enabled=False):
            response = self.request(
                "committee.gruene_sherpa_sync",
                {"id": 1, "gruene_sherpa_manager_roles": [SPRECHER]},
            )
            self.assert_status_code(response, 400)
            self.assertEqual(self.message(response), "Sherpa is not connected.")
            self.assertEqual(self.admins(), ([clara], [clara]))
            # Removing all roles works without Sherpa.
            self.sync([])
        self.assertEqual(self.admins(), ([], []))


class GrueneSherpaCommitteePermissionTest(GrueneSherpaCommitteeBase):
    def setUp(self) -> None:
        super().setUp()
        self.create_committee(2)
        self.create_committee(3, parent_id=2)
        self.user = self.create_user("manager")

    def login_with(
        self,
        committee_ids: list[int] = [],
        level: OrganizationManagementLevel | None = None,
    ) -> None:
        # Set the rights before the login: the login writes the user.
        if committee_ids:
            self.set_committee_management_level(committee_ids, self.user)
        if level:
            self.set_organization_management_level(level, self.user)
        self.login(self.user)

    def request_sync(self, committee_id: int) -> Any:
        return self.request(
            "committee.gruene_sherpa_sync",
            {"id": committee_id, "gruene_sherpa_manager_roles": [SPRECHER]},
        )

    def test_organization_manager(self) -> None:
        self.login_with(level=OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION)
        self.assert_status_code(self.request_sync(1), 200)

    def test_committee_manager(self) -> None:
        self.login_with([1])
        self.assert_status_code(self.request_sync(1), 200)

    def test_parent_committee_manager(self) -> None:
        self.login_with([2])
        self.assert_status_code(self.request_sync(3), 200)

    def test_no_permission(self) -> None:
        self.login_with([2], OrganizationManagementLevel.CAN_MANAGE_USERS)
        response = self.request_sync(1)
        self.assert_status_code(response, 403)
        self.assertIn(
            "Missing permissions: OrganizationManagementLevel can_manage_organization in organization 1 or CommitteeManagementLevel can_manage in committee 1",
            response.json["message"],
        )
        self.assert_model_exists("committee/1", {"gruene_sherpa_manager_roles": None})

    def test_restricted_same_level(self) -> None:
        self.set_models(
            {
                ONE_ORGANIZATION_FQID: {
                    "restrict_editing_same_level_committee_admins": True
                }
            }
        )
        self.login_with([1, 3])
        response = self.request_sync(1)
        self.assert_status_code(response, 403)
        self.assertIn(
            "Missing OrganizationManagementLevel: can_manage_organization",
            response.json["message"],
        )
        response = self.request_sync(3)
        self.assert_status_code(response, 403)
        self.assertIn(
            "CommitteeManagementLevel can_manage in committee 2",
            response.json["message"],
        )

    def test_restricted_same_level_parent(self) -> None:
        self.set_models(
            {
                ONE_ORGANIZATION_FQID: {
                    "restrict_editing_same_level_committee_admins": True
                }
            }
        )
        self.login_with([2])
        self.assert_status_code(self.request_sync(3), 200)
