# GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
from openslides_backend.permissions.permissions import Permissions
from tests.system.action.gruene_sherpa_rule.sherpa_fixture import (
    BAG_EUROPA,
    KV_ERFURT,
    LV_SN,
    sherpa_fixture,
)

from .base import BasePresenterTestCase


class GrueneSherpaPresenterTest(BasePresenterTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.enterContext(sherpa_fixture())
        self.create_meeting()
        self.set_models(
            {
                "group/3": {"name": "Delegierte"},
                "group/4": {"name": "Gäste", "meeting_id": 1},
            }
        )

    def as_user_manager(self, permission: bool = True) -> None:
        self.user_id = self.create_user("manager", [3])
        if permission:
            self.set_group_permissions(3, [Permissions.User.CAN_MANAGE])
        self.login(self.user_id)

    def test_catalog(self) -> None:
        status, data = self.request("gruene_sherpa_catalog", {"meeting_id": 1})
        self.assertEqual(status, 200)
        self.assertTrue(data["available"])
        self.assertEqual(
            [gender["key"] for gender in data["genders"]],
            ["female", "male", "diverse", "none"],
        )
        self.assertIn(
            {
                "key": "lv-th",
                "name": "LV Thüringen",
                "type": "Landesverband",
                "parent": "bv",
            },
            data["units"],
        )
        self.assertIn(
            {
                "key": "bag-europa-sprecher",
                "name": "Sprecher*innen BAG Europa",
                "category": "Arbeitsgemeinschaften",
            },
            data["roles"],
        )
        self.assertIn(
            {
                "unit": "kv-jena",
                "key": "vorstand",
                "name": "Kreisvorstand",
                "category": "Vorstand und Kommissionen",
            },
            data["groups"],
        )
        self.assertIn(
            {
                "unit": "kv-jena",
                "key": "mitglieder",
                "name": "Alle Mitglieder der Gliederung",
            },
            data["groups"],
        )
        # The catalog contains neither members nor the roles behind the groups
        # of the test data.
        self.assertNotIn("members", data)
        self.assertTrue(all("roles" not in group for group in data["groups"]))

    def test_catalog_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            status, data = self.request("gruene_sherpa_catalog", {"meeting_id": 1})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"available": False})

    def test_catalog_permission(self) -> None:
        self.as_user_manager()
        status, data = self.request("gruene_sherpa_catalog", {"meeting_id": 1})
        self.assertEqual(status, 200)
        self.assertTrue(data["available"])

    def test_catalog_no_permission(self) -> None:
        self.as_user_manager(permission=False)
        status, data = self.request("gruene_sherpa_catalog", {"meeting_id": 1})
        self.assertEqual(status, 403)
        self.assertIn("Missing permission: user.can_manage", data["message"])

    def test_preview_stored_rules(self) -> None:
        # Relations between groups and rules are written on the side of the
        # groups.
        self.set_models(
            {
                "gruene_sherpa_rule/1": {"meeting_id": 1, **LV_SN},
                "group/3": {"gruene_sherpa_rule_ids": [1]},
            }
        )
        status, data = self.request("gruene_sherpa_preview", {"meeting_id": 1})
        self.assertEqual(status, 200)
        self.assertEqual(
            data,
            {
                "members": 1,
                "created": 1,
                "added": 0,
                "changed": 0,
                "removed": 0,
                "unchanged": 0,
                "vote_running": False,
                "rule_members": [1],
                "created_persons": [
                    {
                        "name": "Clara Conrad",
                        "member_number": "1003",
                        "added_group_ids": [3],
                    }
                ],
                "added_persons": [],
                "changed_persons": [],
                "removed_persons": [],
            },
        )
        # The preview changes nothing.
        self.assert_model_not_exists("user/2")

    def test_preview_unsaved_rules(self) -> None:
        self.set_models(
            {
                "user/5": {
                    "username": "anna",
                    "saml_id": "sso-anna",
                    "is_active": True,
                },
                "user/6": {
                    "username": "ben",
                    "first_name": "Ben",
                    "last_name": "Berg",
                    "member_number": "1002",
                    "is_active": True,
                },
                "gruene_sherpa_rule/1": {"meeting_id": 1, **LV_SN},
                "group/3": {"gruene_sherpa_rule_ids": [1]},
            }
        )
        self.set_user_groups(5, [4])
        # Ben came through a permission group that no longer matches him.
        meeting_user_id = self.set_user_groups(6, [3])[0]
        self.set_models(
            {"group/3": {"gruene_sherpa_meeting_user_ids": [meeting_user_id]}}
        )
        status, data = self.request(
            "gruene_sherpa_preview",
            {"meeting_id": 1, "rules": [{**BAG_EUROPA, "group_ids": [3]}]},
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            {key: data[key] for key in ("members", "created", "changed", "removed")},
            {"members": 2, "created": 1, "changed": 1, "removed": 1},
        )
        self.assertEqual(
            data["created_persons"],
            [{"name": "Clara Conrad", "member_number": "1003", "added_group_ids": [3]}],
        )
        self.assertEqual(
            data["changed_persons"],
            [
                {
                    "user_id": 5,
                    "name": "anna",
                    "added_group_ids": [3],
                    "removed_group_ids": [],
                }
            ],
        )
        self.assertEqual(
            data["removed_persons"],
            [
                {
                    "user_id": 6,
                    "name": "Ben Berg",
                    "added_group_ids": [],
                    "removed_group_ids": [3],
                }
            ],
        )

    def test_preview_ignores_foreign_groups(self) -> None:
        self.create_meeting(7)
        status, data = self.request(
            "gruene_sherpa_preview",
            {
                "meeting_id": 1,
                "rules": [{**BAG_EUROPA, "group_ids": [2, 9]}],
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["members"], 0)
        # The permission group matches two members, but has no allowed group.
        self.assertEqual(data["rule_members"], [2])

    def test_preview_vote_running(self) -> None:
        self.create_topic(1, 1)
        self.set_models(
            {
                "poll/1": {
                    "title": "Abstimmung",
                    "type": "named",
                    "backend": "fast",
                    "pollmethod": "YNA",
                    "onehundred_percent_base": "YNA",
                    "state": "started",
                    "meeting_id": 1,
                    "content_object_id": "topic/1",
                }
            }
        )
        status, data = self.request("gruene_sherpa_preview", {"meeting_id": 1})
        self.assertEqual(status, 200)
        self.assertTrue(data["vote_running"])

    def test_preview_rule_without_groups(self) -> None:
        status, data = self.request(
            "gruene_sherpa_preview",
            {"meeting_id": 1, "rules": [{**BAG_EUROPA, "group_ids": []}]},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["rule_members"], [2])
        self.assertEqual(data["created"], 0)

    def test_preview_unknown_group(self) -> None:
        # E.g. a group that Sherpa no longer has: it has no members.
        status, data = self.request(
            "gruene_sherpa_preview",
            {
                "meeting_id": 1,
                "rules": [
                    {"unit": "kv-erfurt", "sherpa_group": "vorstand", "group_ids": [3]},
                    {**KV_ERFURT, "group_ids": [3]},
                ],
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["rule_members"], [0, 2])
        self.assertEqual(data["created"], 2)

    def test_preview_invalid_rules(self) -> None:
        for rule in (
            {"unit": "", "sherpa_group": "mitglieder", "group_ids": [3]},
            {"unit": "kv-jena", "group_ids": [3]},
            {"conditions": [{"type": "unit", "values": ["kv-jena"]}], "group_ids": [3]},
        ):
            status, data = self.request(
                "gruene_sherpa_preview", {"meeting_id": 1, "rules": [rule]}
            )
            self.assertEqual(status, 400)

    def test_preview_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            status, data = self.request("gruene_sherpa_preview", {"meeting_id": 1})
        self.assertEqual(status, 400)
        self.assertEqual(data["message"], "Sherpa is not connected.")

    def test_preview_no_permission(self) -> None:
        self.as_user_manager(permission=False)
        status, data = self.request("gruene_sherpa_preview", {"meeting_id": 1})
        self.assertEqual(status, 403)
