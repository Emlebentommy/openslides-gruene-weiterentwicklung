# GRUENE: Stimmkarte (Wunsch 8)
from typing import Any

from openslides_backend.permissions.permissions import Permissions
from tests.system.action.gruene_vote_card.vote_card_fixture import GrueneVoteCardFixture

from .base import BasePresenterTestCase


class GrueneVoteCardPresenterTest(GrueneVoteCardFixture, BasePresenterTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.setup_vote_card()

    def vote_card(self, name: str | None = None) -> dict[str, Any]:
        if name:
            self.login(self.uid[name])
        status, data = self.request("gruene_vote_card", {"meeting_id": 1})
        self.assertEqual(status, 200, data)
        return data

    def members(self, level: dict[str, Any]) -> dict[str, dict[str, Any]]:
        return {member["name"]: member for member in level["members"]}

    def test_delegate_sees_own_structure_level(self) -> None:
        self.delegate("carl", "frida")
        data = self.vote_card("anna")
        self.assertEqual(
            {key: value for key, value in data.items() if key != "structure_levels"},
            {
                "enabled": True,
                "can_manage": False,
                "can_see_all": False,
                "gender_quota": True,
                "delegations_enabled": True,
                "forbid_delegator_to_vote": True,
                "groups_configured": True,
                "poll_running": False,
                "own_meeting_user_id": self.mu["anna"],
                "own_role": "delegate",
                "without_structure_level": [],
            },
        )
        (level,) = data["structure_levels"]
        members = self.members(level)
        self.assertEqual(
            {key: value for key, value in level.items() if key != "members"},
            {
                "id": 1,
                "name": "KV Erfurt",
                "color": None,
                "seats": 4,
                "vote_cards": 4,
                # Anna, Berta and Frida with Carl's vote card
                "female_holders": 3,
                "required_female": 2,
            },
        )
        # Delegates first, then substitutes, each by name.
        self.assertEqual(
            list(members),
            [
                "Anna Muster",
                "Berta Muster",
                "Carl Muster",
                "Dirk Muster",
                "Frida Muster",
                "Max Muster",
            ],
        )
        self.assertEqual(
            members["Anna Muster"],
            {
                "meeting_user_id": self.mu["anna"],
                "user_id": self.uid["anna"],
                "name": "Anna Muster",
                "role": "delegate",
                "gender": "female",
                "female": True,
                "present": True,
                "several_structure_levels": False,
                "vote_delegated_to": None,
                "vote_delegations_from": [],
                "can_act": True,
                "transfer_problem": None,
                "transfer_targets": [
                    {
                        "meeting_user_id": self.mu["frida"],
                        "problem": "substitute_holds_card",
                    },
                    # 3 women hold vote cards, so Max is fine.
                    {"meeting_user_id": self.mu["max"], "problem": None},
                ],
            },
        )
        self.assertEqual(
            members["Carl Muster"]["vote_delegated_to"],
            {"meeting_user_id": self.mu["frida"], "name": "Frida Muster"},
        )
        self.assertFalse(members["Carl Muster"]["can_act"])
        self.assertNotIn("transfer_targets", members["Carl Muster"])
        self.assertEqual(
            members["Frida Muster"]["vote_delegations_from"],
            [{"meeting_user_id": self.mu["carl"], "name": "Carl Muster"}],
        )
        self.assertIsNone(members["Dirk Muster"]["gender"])
        self.assertEqual(members["Max Muster"]["gender"], "diverse")
        self.assertFalse(members["Max Muster"]["present"])

    def test_quota_problem(self) -> None:
        data = self.vote_card("anna")
        anna = self.members(data["structure_levels"][0])["Anna Muster"]
        self.assertEqual(
            anna["transfer_targets"],
            [
                {"meeting_user_id": self.mu["frida"], "problem": None},
                {"meeting_user_id": self.mu["max"], "problem": "quota"},
            ],
        )

    def test_transferred_and_poll(self) -> None:
        self.delegate("anna", "frida")
        anna = self.members(self.vote_card("anna")["structure_levels"][0])[
            "Anna Muster"
        ]
        self.assertEqual(anna["revoke_problem"], None)
        self.assertNotIn("transfer_targets", anna)
        self.start_poll()
        data = self.vote_card()
        self.assertTrue(data["poll_running"])
        anna = self.members(data["structure_levels"][0])["Anna Muster"]
        self.assertEqual(anna["revoke_problem"], "poll_running")

    def test_substitute(self) -> None:
        data = self.vote_card("greta")
        self.assertEqual(data["own_role"], "substitute")
        (level,) = data["structure_levels"]
        self.assertEqual(level["name"], "KV Weimar")
        self.assertEqual(
            [(m["name"], m["can_act"]) for m in level["members"]],
            [("Emil Muster", False), ("Greta Muster", False)],
        )

    def test_without_structure_level(self) -> None:
        self.set_models(
            {f"meeting_user/{self.mu['anna']}": {"structure_level_ids": []}}
        )
        data = self.vote_card("anna")
        self.assertEqual(data["structure_levels"], [])
        (anna,) = data["without_structure_level"]
        self.assertEqual(anna["name"], "Anna Muster")
        self.assertEqual(anna["transfer_problem"], "structure_level")

    def test_manager_sees_all(self) -> None:
        self.set_models({"structure_level/3": {"meeting_id": 1, "name": "KV Jena"}})
        user_id = self.create_user("manager", [1])
        self.set_group_permissions(1, [Permissions.User.CAN_MANAGE])
        self.login(user_id)
        data = self.vote_card()
        self.assertTrue(data["can_manage"])
        self.assertTrue(data["can_see_all"])
        self.assertIsNone(data["own_role"])
        # KV Jena has neither people nor seats.
        self.assertEqual(
            [level["name"] for level in data["structure_levels"]],
            ["KV Erfurt", "KV Weimar"],
        )
        weimar = self.members(data["structure_levels"][1])
        self.assertTrue(weimar["Emil Muster"]["can_act"])
        self.assertEqual(
            weimar["Emil Muster"]["transfer_targets"],
            [{"meeting_user_id": self.mu["greta"], "problem": None}],
        )
        self.assertFalse(weimar["Greta Muster"]["can_act"])

    def test_user_can_see_reads_only(self) -> None:
        user_id = self.create_user("presidium", [1])
        self.set_group_permissions(1, [Permissions.User.CAN_SEE])
        self.login(user_id)
        data = self.vote_card()
        self.assertFalse(data["can_manage"])
        self.assertEqual(len(data["structure_levels"]), 2)
        self.assertFalse(
            any(
                member["can_act"]
                for level in data["structure_levels"]
                for member in level["members"]
            )
        )

    def test_delegate_who_may_see_participants(self) -> None:
        # user.can_edit_own_delegation includes user.can_see. Delegates still
        # see only their own structure level.
        self.set_group_permissions(3, [Permissions.User.CAN_EDIT_OWN_DELEGATION])
        data = self.vote_card("anna")
        self.assertFalse(data["can_see_all"])
        self.assertEqual(
            [level["name"] for level in data["structure_levels"]], ["KV Erfurt"]
        )

    def test_manager_with_role_sees_own_level_first(self) -> None:
        self.set_group_permissions(3, [Permissions.User.CAN_MANAGE])
        data = self.vote_card("emil")
        self.assertTrue(data["can_see_all"])
        self.assertEqual(data["own_role"], "delegate")
        self.assertEqual(
            [level["name"] for level in data["structure_levels"]],
            ["KV Weimar", "KV Erfurt"],
        )
        erfurt = self.members(data["structure_levels"][1])
        self.assertTrue(erfurt["Anna Muster"]["can_act"])

    def test_participant_without_role(self) -> None:
        user_id = self.create_user("gast", [1])
        self.login(user_id)
        data = self.vote_card()
        self.assertEqual(data["structure_levels"], [])
        self.assertIsNone(data["own_role"])

    def test_not_in_meeting(self) -> None:
        user_id = self.create_user("fremd", [])
        self.login(user_id)
        status, data = self.request("gruene_vote_card", {"meeting_id": 1})
        self.assertEqual(status, 403)

    def test_disabled(self) -> None:
        self.set_models({"meeting/1": {"gruene_vote_card_enabled": False}})
        self.assertEqual(
            self.vote_card("anna"), {"enabled": False, "can_manage": False}
        )
