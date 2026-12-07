# GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
from pathlib import Path
from typing import Any
from unittest import TestCase

from openslides_backend.permissions.permissions import Permissions
from openslides_backend.services.sherpa import testdaten
from openslides_backend.services.sherpa.testdaten import SherpaTestdatenAdapter
from openslides_backend.shared.filters import And, FilterOperator
from tests.system.action.base import BaseActionTestCase

from .sherpa_fixture import BAG_EUROPA, KV_JENA, WOMEN_TH, sherpa_fixture


class GrueneSherpaBase(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.enterContext(sherpa_fixture())
        self.create_meeting()
        self.set_models(
            {
                "group/1": {"name": "Standard"},
                "group/2": {"name": "Admin"},
                "group/3": {"name": "Delegierte"},
                "group/4": {"name": "Gäste", "meeting_id": 1},
                "gender/1": {"name": "male"},
                "gender/2": {"name": "female"},
                "gender/3": {"name": "diverse"},
                "gender/4": {"name": "non-binary"},
            }
        )

    def message(self, response: Any) -> str:
        """The error message with its arguments filled in, as the client shows it."""
        message = response.json["message"]
        for key, value in (response.json.get("message_args") or {}).items():
            message = message.replace("{{" + key + "}}", str(value))
        return message

    def add_rule(self, conditions: list[dict[str, Any]], group_ids: list[int]) -> int:
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, "conditions": conditions, "group_ids": group_ids},
        )
        self.assert_status_code(response, 200)
        return response.json["results"][0][0]["id"]

    def sync(self, internal: bool = False) -> dict[str, Any]:
        response = self.request(
            "meeting.gruene_sherpa_sync", {"id": 1}, internal=internal
        )
        self.assert_status_code(response, 200)
        return response.json["results"][0][0]

    def meeting_user(self, user_id: int) -> dict[str, Any] | None:
        meeting_users = self.datastore.filter(
            "meeting_user",
            And(
                FilterOperator("meeting_id", "=", 1),
                FilterOperator("user_id", "=", user_id),
            ),
            ["group_ids", "gruene_sherpa_group_ids"],
            lock_result=False,
        )
        return next(iter(meeting_users.values()), None)

    def user_id_by_username(self, username: str) -> int:
        users = self.datastore.filter(
            "user",
            FilterOperator("username", "=", username),
            ["id"],
            lock_result=False,
        )
        assert len(users) == 1, f"user {username} not found"
        return next(iter(users))

    def groups(self, user_id: int) -> tuple[list[int], list[int]]:
        meeting_user = self.meeting_user(user_id) or {}
        return (
            sorted(meeting_user.get("group_ids") or []),
            sorted(meeting_user.get("gruene_sherpa_group_ids") or []),
        )


class GrueneSherpaRuleTest(GrueneSherpaBase):
    def test_create(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {
                "meeting_id": 1,
                "name": "Frauen aus Thüringen",
                "conditions": WOMEN_TH,
                "group_ids": [3, 4],
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_sherpa_rule/1",
            {
                "meeting_id": 1,
                "name": "Frauen aus Thüringen",
                "conditions": WOMEN_TH,
                "group_ids": [3, 4],
            },
        )
        self.assert_model_exists("meeting/1", {"gruene_sherpa_rule_ids": [1]})
        self.assert_model_exists("group/3", {"gruene_sherpa_rule_ids": [1]})
        # Saving a rule changes no participants, only the sync does.
        self.assertIsNone(self.get_model("meeting/1").get("meeting_user_ids"))

    def test_create_unknown_key(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {
                "meeting_id": 1,
                "conditions": [{"type": "role", "values": ["bag-europa", "bag-mars"]}],
                "group_ids": [3],
            },
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response), "The Sherpa key bag-mars does not exist."
        )
        self.assert_model_not_exists("gruene_sherpa_rule/1")

    def test_create_key_of_other_type(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {
                "meeting_id": 1,
                "conditions": [{"type": "unit", "values": ["female"]}],
                "group_ids": [3],
            },
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response), "The Sherpa key female does not exist."
        )

    def test_create_invalid_conditions(self) -> None:
        for conditions in (
            [],
            [{"type": "age", "values": ["30"]}],
            [{"type": "role", "values": []}],
            [{"type": "role", "values": ["bag-europa", "bag-europa"]}],
            [{"type": "role", "values": ["bag-europa"], "not": True}],
        ):
            response = self.request(
                "gruene_sherpa_rule.create",
                {"meeting_id": 1, "conditions": conditions, "group_ids": [3]},
            )
            self.assert_status_code(response, 400)
        self.assert_model_not_exists("gruene_sherpa_rule/1")

    def test_create_needs_group(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": []},
        )
        self.assert_status_code(response, 400)

    def test_create_admin_group(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": [3, 2]},
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "must not add participants to the admin group", self.message(response)
        )

    def test_create_group_of_other_meeting(self) -> None:
        self.create_meeting(7)
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": [9]},
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response), "The group 9 does not belong to this meeting."
        )

    def test_create_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            response = self.request(
                "gruene_sherpa_rule.create",
                {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": [3]},
            )
        self.assert_status_code(response, 400)
        self.assertEqual(self.message(response), "Sherpa is not connected.")

    def test_create_no_permission(self) -> None:
        self.base_permission_test(
            {},
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": [3]},
        )

    def test_create_permission(self) -> None:
        self.base_permission_test(
            {},
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": [3]},
            Permissions.User.CAN_MANAGE,
        )

    def test_update(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request(
            "gruene_sherpa_rule.update",
            {"id": 1, "name": "Kreis Jena", "conditions": KV_JENA, "group_ids": [4]},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_sherpa_rule/1",
            {"name": "Kreis Jena", "conditions": KV_JENA, "group_ids": [4]},
        )
        self.assert_model_exists("group/3", {"gruene_sherpa_rule_ids": None})

    def test_update_checks(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request(
            "gruene_sherpa_rule.update", {"id": 1, "group_ids": [2]}
        )
        self.assert_status_code(response, 400)
        response = self.request(
            "gruene_sherpa_rule.update",
            {"id": 1, "conditions": [{"type": "gender", "values": ["robot"]}]},
        )
        self.assert_status_code(response, 400)
        self.assertEqual(self.message(response), "The Sherpa key robot does not exist.")
        self.assert_model_exists(
            "gruene_sherpa_rule/1", {"conditions": BAG_EUROPA, "group_ids": [3]}
        )

    def test_update_no_permission(self) -> None:
        self.base_permission_test(
            {
                "gruene_sherpa_rule/1": {
                    "meeting_id": 1,
                    "name": "Alt",
                    "group_ids": [3],
                }
            },
            "gruene_sherpa_rule.update",
            {"id": 1, "name": "Neu"},
        )

    def test_delete(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request("gruene_sherpa_rule.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_sherpa_rule/1")
        self.assert_model_exists("meeting/1", {"gruene_sherpa_rule_ids": None})

    def test_delete_permission(self) -> None:
        self.base_permission_test(
            {"gruene_sherpa_rule/1": {"meeting_id": 1, "group_ids": [3]}},
            "gruene_sherpa_rule.delete",
            {"id": 1},
            Permissions.User.CAN_MANAGE,
        )

    def test_deleting_a_group_keeps_the_rule(self) -> None:
        self.add_rule(BAG_EUROPA, [3, 4])
        response = self.request("group.delete", {"id": 4})
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_sherpa_rule/1", {"group_ids": [3]})


class GrueneSherpaSyncTest(GrueneSherpaBase):
    def test_sync_creates_accounts(self) -> None:
        self.add_rule(WOMEN_TH, [3])
        result = self.sync()
        self.assertEqual(
            result,
            {
                "id": 1,
                "members": 1,
                "created": 1,
                "added": 0,
                "changed": 0,
                "removed": 0,
                "unchanged": 0,
            },
        )
        anna = self.user_id_by_username("anna.arndt")
        self.assert_model_exists(
            f"user/{anna}",
            {
                "first_name": "Anna",
                "last_name": "Arndt",
                "saml_id": "sso-anna",
                "member_number": "1001",
                "email": "anna.arndt@example.org",
                "gender_id": 2,
                "is_active": True,
                "is_physical_person": True,
                "meeting_ids": [1],
            },
        )
        self.assertEqual(self.groups(anna), ([3], [3]))
        meeting = self.get_model("meeting/1")
        self.assertIsNotNone(meeting.get("gruene_sherpa_synced_at"))
        self.assertEqual(
            meeting.get("gruene_sherpa_sync_result"),
            {
                "members": 1,
                "created": 1,
                "added": 0,
                "changed": 0,
                "removed": 0,
                "unchanged": 0,
            },
        )

    def test_sync_twice_changes_nothing(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        self.sync()
        result = self.sync()
        self.assertEqual(
            {key: result[key] for key in ("members", "created", "added", "unchanged")},
            {"members": 2, "created": 0, "added": 0, "unchanged": 2},
        )

    def test_sync_multiple_rules_and_groups(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        self.add_rule(KV_JENA, [3, 4])
        result = self.sync()
        self.assertEqual(result["members"], 4)
        self.assertEqual(result["created"], 4)
        self.assertEqual(
            self.groups(self.user_id_by_username("anna.arndt")), ([3], [3])
        )
        self.assertEqual(
            self.groups(self.user_id_by_username("clara.conrad")), ([3], [3])
        )
        # Dana has no GrünesNetz name, Emil's contains a space: the username
        # comes from the names. Emil's email is invalid and stays empty, his
        # gender "keine Angabe" too.
        dana = self.user_id_by_username("DanaDorn")
        emil = self.user_id_by_username("EmilErnst")
        self.assertEqual(self.groups(dana), ([3, 4], [3, 4]))
        self.assert_model_exists(
            f"user/{dana}", {"member_number": "1004", "gender_id": 3}
        )
        self.assertIsNone(self.get_model(f"user/{dana}").get("saml_id"))
        user_emil = self.get_model(f"user/{emil}")
        self.assertEqual(user_emil.get("saml_id"), "sso-emil")
        self.assertIsNone(user_emil.get("email"))
        self.assertIsNone(user_emil.get("gender_id"))

    def test_sync_uses_existing_accounts(self) -> None:
        self.set_models(
            {
                # Found by SSO-ID, keeps its own data and gets the empty fields.
                "user/5": {
                    "username": "anna",
                    "saml_id": "sso-anna",
                    "first_name": "Anni",
                    "is_active": True,
                },
                # Found by member number, already in the meeting with a group
                # of its own.
                "user/6": {
                    "username": "clara",
                    "member_number": "1003",
                    "email": "clara@privat.example",
                    "is_active": True,
                },
            }
        )
        self.set_user_groups(6, [4])
        self.add_rule(BAG_EUROPA, [3])
        result = self.sync()
        self.assertEqual(
            {key: result[key] for key in ("created", "added", "changed")},
            {"created": 0, "added": 1, "changed": 1},
        )
        self.assert_model_exists(
            "user/5",
            {
                "username": "anna",
                "first_name": "Anni",
                "last_name": "Arndt",
                "email": "anna.arndt@example.org",
                "gender_id": 2,
                "member_number": "1001",
            },
        )
        self.assert_model_exists(
            "user/6",
            {"email": "clara@privat.example", "last_name": "Conrad"},
        )
        self.assertIsNone(self.get_model("user/6").get("saml_id"))
        self.assertEqual(self.groups(5), ([3], [3]))
        self.assertEqual(self.groups(6), ([3, 4], [3]))

    def test_sync_finds_sso_id_as_member_number(self) -> None:
        # The live system stores the SSO-ID as member number.
        self.set_models(
            {
                "user/5": {
                    "username": "ben",
                    "member_number": "sso-ben",
                    "is_active": True,
                }
            }
        )
        self.add_rule([{"type": "gender", "values": ["male"]}], [3])
        result = self.sync()
        self.assertEqual(result["created"], 0)
        self.assertEqual(self.groups(5), ([3], [3]))
        # The member number stays as it is.
        self.assert_model_exists("user/5", {"member_number": "sso-ben"})

    def test_sync_keeps_manual_group(self) -> None:
        self.set_models(
            {"user/5": {"username": "anna", "saml_id": "sso-anna", "is_active": True}}
        )
        # Anna is already in group 3 by hand: the rule does not manage it.
        self.set_user_groups(5, [3])
        self.add_rule(BAG_EUROPA, [3, 4])
        self.sync()
        self.assertEqual(self.groups(5), ([3, 4], [4]))
        self.request("gruene_sherpa_rule.delete", {"id": 1})
        result = self.sync()
        self.assertEqual(result["changed"], 1)
        self.assertEqual(result["removed"], 1)  # Clara
        self.assertEqual(self.groups(5), ([3], []))

    def test_sync_removes_only_rule_participants(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        self.sync()
        anna = self.user_id_by_username("anna.arndt")
        clara = self.user_id_by_username("clara.conrad")
        # Clara also gets a group by hand.
        response = self.request(
            "user.update", {"id": clara, "meeting_id": 1, "group_ids": [3, 4]}
        )
        self.assert_status_code(response, 200)
        response = self.request(
            "gruene_sherpa_rule.update",
            {"id": 1, "conditions": [{"type": "role", "values": ["kv-jena-vorstand"]}]},
        )
        self.assert_status_code(response, 200)
        result = self.sync()
        self.assertEqual(
            {key: result[key] for key in ("created", "changed", "removed")},
            {"created": 2, "changed": 1, "removed": 1},
        )
        # Anna leaves the meeting, her account stays.
        self.assertIsNone(self.meeting_user(anna))
        self.assert_model_exists(f"user/{anna}", {"username": "anna.arndt"})
        self.assertEqual(self.groups(clara), ([4], []))

    def test_sync_readds_rule_group_removed_by_hand(self) -> None:
        self.add_rule(WOMEN_TH, [3, 4])
        self.sync()
        anna = self.user_id_by_username("anna.arndt")
        response = self.request(
            "user.update", {"id": anna, "meeting_id": 1, "group_ids": [3]}
        )
        self.assert_status_code(response, 200)
        result = self.sync()
        self.assertEqual(result["changed"], 1)
        self.assertEqual(self.groups(anna), ([3, 4], [3, 4]))

    def test_sync_ignores_participants_without_rules(self) -> None:
        self.set_models({"user/5": {"username": "gast", "is_active": True}})
        self.set_user_groups(5, [4])
        self.add_rule(WOMEN_TH, [3])
        result = self.sync()
        self.assertEqual(result["removed"], 0)
        self.assertEqual(self.groups(5), ([4], []))

    def test_sync_without_rules(self) -> None:
        result = self.sync()
        self.assertEqual(result["members"], 0)
        self.assertIsNotNone(self.get_model("meeting/1").get("gruene_sherpa_synced_at"))

    def test_sync_in_one_request_with_rule_changes(self) -> None:
        response = self.request_json(
            [
                {
                    "action": "gruene_sherpa_rule.create",
                    "data": [
                        {"meeting_id": 1, "conditions": WOMEN_TH, "group_ids": [3]}
                    ],
                },
                {"action": "meeting.gruene_sherpa_sync", "data": [{"id": 1}]},
            ]
        )
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["results"][1][0]["created"], 1)

    def test_sync_in_one_request_with_rule_delete(self) -> None:
        # The client saves this way when a rule was removed on the page.
        self.add_rule(WOMEN_TH, [3])
        self.add_rule(BAG_EUROPA, [4])
        self.sync()
        anna = self.user_id_by_username("anna.arndt")
        response = self.request_json(
            [
                {"action": "gruene_sherpa_rule.delete", "data": [{"id": 1}]},
                {"action": "meeting.gruene_sherpa_sync", "data": [{"id": 1}]},
            ]
        )
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_sherpa_rule/1")
        result = response.json["results"][1][0]
        self.assertEqual(result["members"], 2)  # BAG Europa only
        self.assertEqual(result["changed"], 1)
        # Anna is also in the BAG Europa: she keeps its group 4 and loses 3.
        self.assertEqual(self.groups(anna), ([4], [4]))

    def test_sync_in_one_request_with_all_rule_changes(self) -> None:
        self.add_rule(WOMEN_TH, [3])
        self.add_rule(KV_JENA, [3])
        response = self.request_json(
            [
                {"action": "gruene_sherpa_rule.delete", "data": [{"id": 1}]},
                {
                    "action": "gruene_sherpa_rule.update",
                    "data": [{"id": 2, "group_ids": [4]}],
                },
                {
                    "action": "gruene_sherpa_rule.create",
                    "data": [
                        {"meeting_id": 1, "conditions": BAG_EUROPA, "group_ids": [3]}
                    ],
                },
                {"action": "meeting.gruene_sherpa_sync", "data": [{"id": 1}]},
            ]
        )
        self.assert_status_code(response, 200)
        rules = self.get_model("meeting/1").get("gruene_sherpa_rule_ids")
        self.assertEqual(sorted(rules or []), [2, 3])
        result = response.json["results"][3][0]
        self.assertEqual((result["members"], result["created"]), (4, 4))
        # The BAG Europa (Anna, Clara) got group 3, KV Jena (Dana, Emil) group 4.
        for username in ("anna.arndt", "clara.conrad"):
            self.assertEqual(
                self.groups(self.user_id_by_username(username)), ([3], [3])
            )
        dana = self.user_id_by_username("DanaDorn")
        self.assertEqual(self.groups(dana), ([4], [4]))

    def test_sync_username_taken(self) -> None:
        self.set_models({"user/5": {"username": "anna.arndt", "is_active": True}})
        self.add_rule(WOMEN_TH, [3])
        self.sync()
        anna = self.user_id_by_username("anna.arndt1")
        self.assert_model_exists(f"user/{anna}", {"saml_id": "sso-anna"})

    def test_sync_vote_running(self) -> None:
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
        self.add_rule(WOMEN_TH, [3])
        response = self.request("meeting.gruene_sherpa_sync", {"id": 1})
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "Participants cannot be synchronized with Sherpa while a vote is running.",
        )
        # The schedule on the server skips the meeting.
        result = self.sync(internal=True)
        self.assertEqual(result, {"id": 1, "skipped": True})
        self.assertIsNone(self.get_model("meeting/1").get("gruene_sherpa_synced_at"))
        self.assertIsNone(self.get_model("meeting/1").get("meeting_user_ids"))
        self.update_model("poll/1", {"state": "finished"})
        self.assertEqual(self.sync(internal=True)["created"], 1)

    def test_sync_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            response = self.request("meeting.gruene_sherpa_sync", {"id": 1})
        self.assert_status_code(response, 400)
        self.assertEqual(self.message(response), "Sherpa is not connected.")

    def test_sync_no_permission(self) -> None:
        self.base_permission_test({}, "meeting.gruene_sherpa_sync", {"id": 1})

    def test_sync_permission(self) -> None:
        self.base_permission_test(
            {}, "meeting.gruene_sherpa_sync", {"id": 1}, Permissions.User.CAN_MANAGE
        )

    def test_sync_archived_meeting(self) -> None:
        self.set_models({"meeting/1": {"is_active_in_organization_id": None}})
        response = self.request("meeting.gruene_sherpa_sync", {"id": 1})
        self.assert_status_code(response, 400)
        self.assertIn("is archived", response.json["message"])


class GrueneSherpaTestdatenTest(TestCase):
    def test_testdaten(self) -> None:
        """The real test data of the VM contain the examples of the docs."""
        adapter = SherpaTestdatenAdapter(
            Path(testdaten.__file__).with_name("testdaten.json")
        )
        catalog = adapter.get_catalog()
        roles = {role["key"]: role["name"] for role in catalog["roles"]}
        self.assertEqual(roles["bag-europa-sprecher"], "Sprecher*innen BAG Europa")
        self.assertEqual(
            roles["bag-europa-stellv-sprecher"], "stellv. Sprecher*innen BAG Europa"
        )
        self.assertEqual(adapter.find_members([]), [])
        women_th = adapter.find_members(
            [
                {"type": "gender", "values": ["female"]},
                {"type": "unit", "values": ["lv-th"]},
            ]
        )
        self.assertTrue(women_th)
        self.assertTrue(
            all(m.gender == "female" and "lv-th" in m.units for m in women_th)
        )
        member = women_th[0]
        assert member.gruenes_netz_name
        self.assertEqual(
            adapter.get_member_by_gruenes_netz_name(member.gruenes_netz_name.upper()),
            member,
        )
        self.assertIsNone(adapter.get_member_by_gruenes_netz_name("niemand.da"))
