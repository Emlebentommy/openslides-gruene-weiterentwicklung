# GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
from pathlib import Path
from typing import Any
from unittest import TestCase

from openslides_backend.permissions.permissions import Permissions
from openslides_backend.services.sherpa import testdaten
from openslides_backend.services.sherpa.testdaten import SherpaTestdatenAdapter
from openslides_backend.shared.filters import And, FilterOperator
from tests.system.action.base import BaseActionTestCase

from .sherpa_fixture import (
    BAG_EUROPA,
    KV_ERFURT,
    KV_JENA,
    KV_JENA_VORSTAND,
    LV_SN,
    sherpa_fixture,
)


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

    def add_rule(self, sherpa_group: dict[str, str], group_ids: list[int]) -> int:
        """Adds a permission group (unit and Sherpa group) with these groups."""
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, **sherpa_group, "group_ids": group_ids},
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
            {"meeting_id": 1, **KV_JENA_VORSTAND, "group_ids": [3, 4]},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_sherpa_rule/1",
            {
                "meeting_id": 1,
                "unit": "kv-jena",
                "sherpa_group": "vorstand",
                "group_ids": [3, 4],
            },
        )
        self.assert_model_exists("meeting/1", {"gruene_sherpa_rule_ids": [1]})
        self.assert_model_exists("group/3", {"gruene_sherpa_rule_ids": [1]})
        # Saving a rule changes no participants, only the sync does.
        self.assertIsNone(self.get_model("meeting/1").get("meeting_user_ids"))

    def test_create_unknown_group(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {
                "meeting_id": 1,
                "unit": "bv",
                "sherpa_group": "bag-mars",
                "group_ids": [3],
            },
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "The Sherpa group bag-mars of the unit bv does not exist.",
        )
        self.assert_model_not_exists("gruene_sherpa_rule/1")

    def test_create_group_of_other_unit(self) -> None:
        # Only the KV Jena has a Kreisvorstand in the fixture.
        response = self.request(
            "gruene_sherpa_rule.create",
            {
                "meeting_id": 1,
                "unit": "kv-erfurt",
                "sherpa_group": "vorstand",
                "group_ids": [3],
            },
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "The Sherpa group vorstand of the unit kv-erfurt does not exist.",
        )
        # A unit without groups (e.g. a Grüne Jugend) cannot be chosen.
        response = self.request(
            "gruene_sherpa_rule.create",
            {
                "meeting_id": 1,
                "unit": "gj-th",
                "sherpa_group": "mitglieder",
                "group_ids": [3],
            },
        )
        self.assert_status_code(response, 400)

    def test_create_invalid(self) -> None:
        for data in (
            {"sherpa_group": "mitglieder"},
            {"unit": "kv-jena"},
            {"unit": "", "sherpa_group": "mitglieder"},
            {"unit": "kv-jena", "sherpa_group": ""},
            {**KV_JENA, "name": "Kreis Jena"},
            {**KV_JENA, "conditions": [{"type": "unit", "values": ["kv-jena"]}]},
        ):
            response = self.request(
                "gruene_sherpa_rule.create",
                {"meeting_id": 1, **data, "group_ids": [3]},
            )
            self.assert_status_code(response, 400)
        self.assert_model_not_exists("gruene_sherpa_rule/1")

    def test_create_maximum(self) -> None:
        self.set_models(
            {
                f"gruene_sherpa_rule/{rule_id}": {"meeting_id": 1, **KV_JENA}
                for rule_id in range(1, 101)
            }
        )
        response = self.request(
            "gruene_sherpa_rule.create", {"meeting_id": 1, **KV_JENA, "group_ids": [3]}
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "A meeting can have at most 100 Sherpa permission groups.",
        )

    def test_create_needs_group(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, **BAG_EUROPA, "group_ids": []},
        )
        self.assert_status_code(response, 400)

    def test_create_admin_group(self) -> None:
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, **BAG_EUROPA, "group_ids": [3, 2]},
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "must not add participants to the admin group", self.message(response)
        )

    def test_create_group_of_other_meeting(self) -> None:
        self.create_meeting(7)
        response = self.request(
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, **BAG_EUROPA, "group_ids": [9]},
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response), "The group 9 does not belong to this meeting."
        )

    def test_create_without_sherpa(self) -> None:
        with sherpa_fixture(enabled=False):
            response = self.request(
                "gruene_sherpa_rule.create",
                {"meeting_id": 1, **BAG_EUROPA, "group_ids": [3]},
            )
        self.assert_status_code(response, 400)
        self.assertEqual(self.message(response), "Sherpa is not connected.")

    def test_create_no_permission(self) -> None:
        self.base_permission_test(
            {},
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, **BAG_EUROPA, "group_ids": [3]},
        )

    def test_create_permission(self) -> None:
        self.base_permission_test(
            {},
            "gruene_sherpa_rule.create",
            {"meeting_id": 1, **BAG_EUROPA, "group_ids": [3]},
            Permissions.User.CAN_MANAGE,
        )

    def test_update(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request(
            "gruene_sherpa_rule.update", {"id": 1, **KV_JENA, "group_ids": [4]}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_sherpa_rule/1",
            {"unit": "kv-jena", "sherpa_group": "mitglieder", "group_ids": [4]},
        )
        self.assert_model_exists("group/3", {"gruene_sherpa_rule_ids": None})

    def test_update_only_sherpa_group(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request(
            "gruene_sherpa_rule.update",
            {"id": 1, "sherpa_group": "bag-europa-sprecher"},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_sherpa_rule/1",
            {"unit": "bv", "sherpa_group": "bag-europa-sprecher", "group_ids": [3]},
        )

    def test_update_checks(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request(
            "gruene_sherpa_rule.update", {"id": 1, "group_ids": [2]}
        )
        self.assert_status_code(response, 400)
        # The group is checked against the stored unit and the other way round.
        response = self.request(
            "gruene_sherpa_rule.update", {"id": 1, "sherpa_group": "vorstand"}
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "The Sherpa group vorstand of the unit bv does not exist.",
        )
        response = self.request(
            "gruene_sherpa_rule.update", {"id": 1, "unit": "kv-jena"}
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            self.message(response),
            "The Sherpa group bag-europa of the unit kv-jena does not exist.",
        )
        response = self.request(
            "gruene_sherpa_rule.update", {"id": 1, "name": "BAG Europa"}
        )
        self.assert_status_code(response, 400)
        self.assert_model_exists(
            "gruene_sherpa_rule/1",
            {"unit": "bv", "sherpa_group": "bag-europa", "group_ids": [3]},
        )

    def test_update_no_permission(self) -> None:
        self.base_permission_test(
            {
                "gruene_sherpa_rule/1": {
                    "meeting_id": 1,
                    **BAG_EUROPA,
                    "group_ids": [3],
                }
            },
            "gruene_sherpa_rule.update",
            {"id": 1, "sherpa_group": "bag-europa-sprecher"},
        )

    def test_delete(self) -> None:
        self.add_rule(BAG_EUROPA, [3])
        response = self.request("gruene_sherpa_rule.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_sherpa_rule/1")
        self.assert_model_exists("meeting/1", {"gruene_sherpa_rule_ids": None})

    def test_delete_permission(self) -> None:
        self.base_permission_test(
            {"gruene_sherpa_rule/1": {"meeting_id": 1, **BAG_EUROPA, "group_ids": [3]}},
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
        self.add_rule(LV_SN, [3])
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
        clara = self.user_id_by_username("clara.conrad")
        self.assert_model_exists(
            f"user/{clara}",
            {
                "first_name": "Clara",
                "last_name": "Conrad",
                "saml_id": "sso-clara",
                "member_number": "1003",
                "email": "clara.conrad@example.org",
                "gender_id": 2,
                "is_active": True,
                "is_physical_person": True,
                "meeting_ids": [1],
            },
        )
        self.assertEqual(self.groups(clara), ([3], [3]))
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
        self.add_rule(KV_ERFURT, [3])
        result = self.sync()
        self.assertEqual(result["created"], 1)  # Anna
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
            "gruene_sherpa_rule.update", {"id": 1, **KV_JENA_VORSTAND}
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
        self.add_rule(LV_SN, [3, 4])
        self.sync()
        clara = self.user_id_by_username("clara.conrad")
        response = self.request(
            "user.update", {"id": clara, "meeting_id": 1, "group_ids": [3]}
        )
        self.assert_status_code(response, 200)
        result = self.sync()
        self.assertEqual(result["changed"], 1)
        self.assertEqual(self.groups(clara), ([3, 4], [3, 4]))

    def test_sync_ignores_participants_without_rules(self) -> None:
        self.set_models({"user/5": {"username": "gast", "is_active": True}})
        self.set_user_groups(5, [4])
        self.add_rule(LV_SN, [3])
        result = self.sync()
        self.assertEqual(result["removed"], 0)
        self.assertEqual(self.groups(5), ([4], []))

    def test_sync_group_of_roles(self) -> None:
        # The Kreisvorstand of the KV Jena: Dana and Emil, not Anna and Ben
        # of the KV Erfurt.
        self.add_rule(KV_JENA_VORSTAND, [4])
        result = self.sync()
        self.assertEqual((result["members"], result["created"]), (2, 2))
        dana = self.user_id_by_username("DanaDorn")
        self.assertEqual(self.groups(dana), ([4], [4]))

    def test_sync_group_unknown_to_sherpa(self) -> None:
        # E.g. a BAG that Sherpa no longer has: nobody belongs to it, the
        # participants it brought leave the meeting.
        self.add_rule(BAG_EUROPA, [3])
        self.sync()
        self.update_model("gruene_sherpa_rule/1", {"sherpa_group": "bag-mars"})
        result = self.sync()
        self.assertEqual((result["members"], result["removed"]), (0, 2))

    def test_sync_without_rules(self) -> None:
        result = self.sync()
        self.assertEqual(result["members"], 0)
        self.assertIsNotNone(self.get_model("meeting/1").get("gruene_sherpa_synced_at"))

    def test_sync_in_one_request_with_rule_changes(self) -> None:
        response = self.request_json(
            [
                {
                    "action": "gruene_sherpa_rule.create",
                    "data": [{"meeting_id": 1, **LV_SN, "group_ids": [3]}],
                },
                {"action": "meeting.gruene_sherpa_sync", "data": [{"id": 1}]},
            ]
        )
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["results"][1][0]["created"], 1)

    def test_sync_in_one_request_with_rule_delete(self) -> None:
        # The client saves this way when a permission group was removed on the
        # page.
        self.add_rule(LV_SN, [3])
        self.add_rule(BAG_EUROPA, [4])
        self.sync()
        clara = self.user_id_by_username("clara.conrad")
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
        # Clara is also in the BAG Europa: she keeps its group 4 and loses 3.
        self.assertEqual(self.groups(clara), ([4], [4]))

    def test_sync_in_one_request_with_all_rule_changes(self) -> None:
        self.add_rule(LV_SN, [3])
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
                    "data": [{"meeting_id": 1, **BAG_EUROPA, "group_ids": [3]}],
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
        self.set_models({"user/5": {"username": "clara.conrad", "is_active": True}})
        self.add_rule(LV_SN, [3])
        self.sync()
        clara = self.user_id_by_username("clara.conrad1")
        self.assert_model_exists(f"user/{clara}", {"saml_id": "sso-clara"})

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
        self.add_rule(LV_SN, [3])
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
        # The first members stay the same when the test data grow (Ä7).
        first = adapter.get_member_by_gruenes_netz_name("kim.busch")
        assert first
        self.assertEqual(first.member_number, "1000001")

    def test_testdaten_groups(self) -> None:
        """Groups of the Sherpa import in the real test data (Ä7)."""
        adapter = SherpaTestdatenAdapter(
            Path(testdaten.__file__).with_name("testdaten.json")
        )
        catalog = adapter.get_catalog()
        units = {unit["key"]: unit for unit in catalog["units"]}
        groups = {(group["unit"], group["key"]): group for group in catalog["groups"]}
        # Bundesverband, all 16 Landesverbände and their Kreisverbände, no
        # Grüne Jugend.
        group_units = {unit for unit, _ in groups}
        self.assertEqual(
            len([u for u in group_units if units[u]["type"] == "Landesverband"]), 16
        )
        self.assertEqual(
            {units[u]["type"] for u in group_units},
            {"Bundesverband", "Landesverband", "Kreisverband"},
        )
        for unit in group_units:
            self.assertIn((unit, "mitglieder"), groups)
            self.assertIn((unit, "vorstand"), groups)
        self.assertEqual(groups[("lv-th", "vorstand")]["name"], "Landesvorstand")
        self.assertIn(("bv", "bdk-antragskommission"), groups)
        self.assertIn(("lv-by", "ldk-antragskommission"), groups)
        self.assertEqual(
            groups[("bv", "bag-europa-sprecher")]["name"],
            "Sprecher*innen-Team der BAG Europa",
        )
        self.assertGreaterEqual(
            len(
                [key for unit, key in groups if unit == "bv" and key.startswith("bag-")]
            ),
            40,
        )
        # Every group has members.
        for unit, key in groups:
            self.assertTrue(adapter.find_group_members(unit, key), (unit, key))
        # All members of a unit include those of the units below it.
        lv_th = adapter.find_group_members("lv-th", "mitglieder")
        self.assertTrue(all("lv-th" in m.units for m in lv_th))
        self.assertGreater(
            len(lv_th), len(adapter.find_group_members("kv-jena", "mitglieder"))
        )
        # The Sprecher*innen-Team of a BAG includes the deputies.
        team = {
            m.member_number
            for m in adapter.find_group_members("bv", "bag-europa-sprecher")
        }
        speakers = {
            m.member_number
            for m in adapter.find_members(
                [
                    {
                        "type": "role",
                        "values": ["bag-europa-sprecher", "bag-europa-stellv-sprecher"],
                    }
                ]
            )
        }
        self.assertEqual(team, speakers)
        self.assertEqual(len(team), 4)
        self.assertEqual(adapter.find_group_members("gj-th", "mitglieder"), [])
        self.assertEqual(adapter.find_group_members("kv-jena", "bag-europa"), [])
