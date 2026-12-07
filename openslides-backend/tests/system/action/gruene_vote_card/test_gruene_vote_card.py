# GRUENE: Stimmkarte (Wunsch 8)
from typing import Any

from openslides_backend.action.actions.gruene_vote_card.logic import (
    gruene_required_female,
)
from openslides_backend.permissions.permissions import Permissions
from tests.system.action.base import BaseActionTestCase

from .vote_card_fixture import FEMALE, MALE, GrueneVoteCardFixture

QUOTA = (
    "The minimum gender quota does not allow this transfer: at least half of "
    "the vote cards of the structure level must stay with women."
)


class GrueneVoteCardTransferTest(GrueneVoteCardFixture, BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.setup_vote_card()

    def as_person(self, name: str) -> None:
        self.login(self.uid[name])

    def as_manager(self) -> None:
        user_id = self.create_user("manager", [1])
        self.set_group_permissions(1, [Permissions.User.CAN_MANAGE])
        self.login(user_id)

    def transfer(self, delegate: str, substitute: str) -> Any:
        return self.request(
            "meeting_user.gruene_vote_card_transfer",
            {"id": self.mu[delegate], "substitute_id": self.mu[substitute]},
        )

    def revoke(self, delegate: str) -> Any:
        return self.request(
            "meeting_user.gruene_vote_card_revoke", {"id": self.mu[delegate]}
        )

    def assert_holder(self, delegate: str, substitute: str | None) -> None:
        self.assert_model_exists(
            f"meeting_user/{self.mu[delegate]}",
            {"vote_delegated_to_id": (self.mu[substitute] if substitute else None)},
        )

    def assert_error(self, response: Any, message: str) -> None:
        self.assert_status_code(response, 400)
        self.assertEqual(response.json["message"], message)

    def test_transfer_woman_to_woman(self) -> None:
        self.as_person("anna")
        response = self.transfer("anna", "frida")
        self.assert_status_code(response, 200)
        self.assert_holder("anna", "frida")
        self.assert_model_exists(
            f"meeting_user/{self.mu['frida']}",
            {"vote_delegations_from_ids": [self.mu["anna"]]},
        )

    def test_transfer_woman_to_open_breaks_quota(self) -> None:
        # 2 women and 2 open: afterwards only 1 of 4 vote cards with women.
        self.as_person("anna")
        self.assert_error(self.transfer("anna", "max"), QUOTA)
        self.assert_holder("anna", None)

    def test_transfer_woman_to_open_with_three_women(self) -> None:
        # 3 women and 1 open: afterwards still 2 of 4.
        self.set_models({f"user/{self.uid['carl']}": {"gender_id": FEMALE}})
        self.as_person("anna")
        self.assert_status_code(self.transfer("anna", "max"), 200)
        self.assert_holder("anna", "max")

    def test_transfer_woman_to_open_without_quota(self) -> None:
        self.set_models({"meeting/1": {"gruene_vote_card_gender_quota": False}})
        self.as_person("anna")
        self.assert_status_code(self.transfer("anna", "max"), 200)

    def test_transfer_open_to_anybody(self) -> None:
        # The number of women does not go down, even below the quota.
        self.set_models({f"user/{self.uid['berta']}": {"gender_id": MALE}})
        self.as_person("carl")
        self.assert_status_code(self.transfer("carl", "max"), 200)
        self.as_person("dirk")
        self.assert_status_code(self.transfer("dirk", "frida"), 200)

    def test_quota_counts_holders(self) -> None:
        # Carl's vote card is with Frida, so women hold 3 of 4: Anna may
        # transfer to Max.
        self.delegate("carl", "frida")
        self.as_person("anna")
        self.assert_status_code(self.transfer("anna", "max"), 200)

    def test_required_female(self) -> None:
        self.assertEqual(
            [gruene_required_female(n) for n in range(6)], [0, 1, 1, 2, 2, 3]
        )

    def test_manager_transfers_for_delegate(self) -> None:
        self.as_manager()
        # The same rules apply.
        self.assert_error(self.transfer("anna", "max"), QUOTA)
        self.assert_status_code(self.transfer("carl", "frida"), 200)
        self.assert_holder("carl", "frida")

    def test_transfer_of_somebody_else(self) -> None:
        self.as_person("anna")
        response = self.transfer("berta", "frida")
        self.assert_status_code(response, 403)
        self.assert_holder("berta", None)

    def test_substitute_cannot_transfer(self) -> None:
        self.as_person("frida")
        self.assert_error(
            self.transfer("frida", "max"), "Only delegates have a vote card."
        )

    def test_transfer_to_delegate(self) -> None:
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "berta"),
            "The vote card can only be transferred to a substitute delegate.",
        )

    def test_transfer_to_other_structure_level(self) -> None:
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "greta"),
            "The substitute delegate belongs to another structure level.",
        )

    def test_substitute_holds_card(self) -> None:
        self.delegate("carl", "frida")
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "frida"),
            "The substitute delegate already holds a vote card.",
        )

    def test_already_transferred(self) -> None:
        self.delegate("anna", "frida")
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "max"),
            "The vote card is already transferred. Take it back first.",
        )

    def test_several_structure_levels(self) -> None:
        self.set_models(
            {f"meeting_user/{self.mu['anna']}": {"structure_level_ids": [1, 2]}}
        )
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "frida"),
            "To transfer the vote card, the delegate needs exactly one structure level.",
        )

    def test_not_during_poll(self) -> None:
        self.start_poll()
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "frida"),
            "While a vote is running, vote cards cannot be transferred or taken back.",
        )

    def test_finished_poll(self) -> None:
        self.start_poll()
        self.set_models({"poll/1": {"state": "finished"}})
        self.as_person("anna")
        self.assert_status_code(self.transfer("anna", "frida"), 200)

    def test_vote_card_disabled(self) -> None:
        self.set_models({"meeting/1": {"gruene_vote_card_enabled": False}})
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "frida"),
            "The vote card is not enabled in this meeting.",
        )

    def test_delegations_disabled(self) -> None:
        self.set_models({"meeting/1": {"users_enable_vote_delegations": False}})
        self.as_person("anna")
        self.assert_error(
            self.transfer("anna", "frida"),
            "Vote delegation is not enabled in this meeting.",
        )

    def test_revoke(self) -> None:
        self.as_person("anna")
        self.assert_status_code(self.transfer("anna", "frida"), 200)
        self.assert_status_code(self.revoke("anna"), 200)
        self.assert_holder("anna", None)
        self.assert_model_exists(
            f"meeting_user/{self.mu['frida']}", {"vote_delegations_from_ids": None}
        )

    def test_revoke_ignores_quota_and_others(self) -> None:
        # Frida holds Carl's vote card and Max holds Dirk's. Carl takes his
        # back although women then hold fewer vote cards; Dirk's stays.
        self.delegate("carl", "frida")
        self.delegate("dirk", "max")
        self.as_person("carl")
        self.assert_status_code(self.revoke("carl"), 200)
        self.assert_holder("carl", None)
        self.assert_holder("dirk", "max")

    def test_revoke_during_poll(self) -> None:
        self.delegate("anna", "frida")
        self.start_poll()
        self.as_person("anna")
        self.assert_error(
            self.revoke("anna"),
            "While a vote is running, vote cards cannot be transferred or taken back.",
        )
        self.assert_holder("anna", "frida")

    def test_revoke_not_transferred(self) -> None:
        self.as_person("anna")
        self.assert_error(self.revoke("anna"), "The vote card is not transferred.")

    def test_revoke_of_somebody_else(self) -> None:
        self.delegate("berta", "frida")
        self.as_person("anna")
        self.assert_status_code(self.revoke("berta"), 403)
        # Not even the substitute who holds it.
        self.as_person("frida")
        self.assert_status_code(self.revoke("berta"), 403)
        self.assert_holder("berta", "frida")

    def test_manager_revokes(self) -> None:
        self.delegate("berta", "frida")
        self.as_manager()
        self.assert_status_code(self.revoke("berta"), 200)
        self.assert_holder("berta", None)

    def test_archived_meeting(self) -> None:
        self.set_models({"meeting/1": {"is_active_in_organization_id": None}})
        self.as_person("anna")
        self.assert_status_code(self.transfer("anna", "frida"), 400)


class GrueneVoteCardSelfDelegationTest(GrueneVoteCardFixture, BaseActionTestCase):
    """user.update_self: no way around the vote card page."""

    def setUp(self) -> None:
        super().setUp()
        self.setup_vote_card()
        self.set_group_permissions(3, [Permissions.User.CAN_EDIT_OWN_DELEGATION])
        self.set_group_permissions(4, [Permissions.User.CAN_EDIT_OWN_DELEGATION])

    def update_self(self, name: str, data: dict[str, Any]) -> Any:
        self.login(self.uid[name])
        return self.request("user.update_self", {"meeting_id": 1, **data})

    def test_delegate_blocked(self) -> None:
        response = self.update_self("anna", {"vote_delegated_to_id": self.mu["max"]})
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"],
            "Delegates and substitute delegates transfer vote cards on the page Vote card.",
        )

    def test_substitute_blocked(self) -> None:
        self.delegate("anna", "frida")
        response = self.update_self("frida", {"vote_delegations_from_ids": []})
        self.assert_status_code(response, 400)

    def test_unchanged_delegation(self) -> None:
        self.delegate("anna", "frida")
        response = self.update_self(
            "anna", {"vote_delegated_to_id": self.mu["frida"], "pronoun": "sie"}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(f"user/{self.uid['anna']}", {"pronoun": "sie"})

    def test_vote_card_disabled(self) -> None:
        self.set_models({"meeting/1": {"gruene_vote_card_enabled": False}})
        response = self.update_self("anna", {"vote_delegated_to_id": self.mu["max"]})
        self.assert_status_code(response, 200)

    def test_other_participants(self) -> None:
        user_id = self.create_user("gast", [1])
        self.set_group_permissions(1, [Permissions.User.CAN_EDIT_OWN_DELEGATION])
        self.login(user_id)
        response = self.request(
            "user.update_self",
            {"meeting_id": 1, "vote_delegated_to_id": self.mu["max"]},
        )
        self.assert_status_code(response, 200)


class GrueneVoteCardSettingsTest(GrueneVoteCardFixture, BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.setup_vote_card()

    def test_set_groups(self) -> None:
        response = self.request(
            "meeting.update",
            {
                "id": 1,
                "gruene_vote_card_delegate_group_ids": [1, 3],
                "gruene_vote_card_substitute_group_ids": [],
                "gruene_vote_card_gender_quota": False,
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "meeting/1",
            {
                "gruene_vote_card_delegate_group_ids": [1, 3],
                "gruene_vote_card_substitute_group_ids": None,
                "gruene_vote_card_gender_quota": False,
            },
        )
        self.assert_model_exists(
            "group/1", {"gruene_vote_card_delegate_for_meeting_id": 1}
        )
        self.assert_model_exists(
            "group/4", {"gruene_vote_card_substitute_for_meeting_id": None}
        )

    def test_group_in_both(self) -> None:
        response = self.request(
            "meeting.update", {"id": 1, "gruene_vote_card_delegate_group_ids": [3, 4]}
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"],
            "A group cannot be the group of the delegates and of the substitute delegates at the same time.",
        )

    def test_group_of_other_meeting(self) -> None:
        self.create_meeting(base=7)
        response = self.request(
            "meeting.update", {"id": 1, "gruene_vote_card_substitute_group_ids": [7]}
        )
        self.assert_status_code(response, 400)

    def test_anonymous_group(self) -> None:
        self.set_models(
            {
                "meeting/1": {"anonymous_group_id": 5},
                "group/5": {"meeting_id": 1, "name": "Public"},
            }
        )
        response = self.request(
            "meeting.update", {"id": 1, "gruene_vote_card_delegate_group_ids": [5]}
        )
        self.assert_status_code(response, 400)
        self.assertIn("Anonymous group is not allowed", response.json["message"])

    def test_structure_level_seats(self) -> None:
        response = self.request(
            "structure_level.create",
            {"meeting_id": 1, "name": "KV Jena", "gruene_delegate_seats": 3},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("structure_level/3", {"gruene_delegate_seats": 3})
        response = self.request(
            "structure_level.update", {"id": 3, "gruene_delegate_seats": 0}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("structure_level/3", {"gruene_delegate_seats": 0})
        response = self.request(
            "structure_level.update", {"id": 3, "gruene_delegate_seats": -1}
        )
        self.assert_status_code(response, 400)
        # The dialog sends null for an empty field.
        response = self.request(
            "structure_level.update", {"id": 3, "gruene_delegate_seats": None}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("structure_level/3", {"gruene_delegate_seats": None})
