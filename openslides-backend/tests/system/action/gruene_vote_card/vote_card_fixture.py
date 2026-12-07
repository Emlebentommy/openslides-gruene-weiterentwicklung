# GRUENE: Stimmkarte (Wunsch 8)
from typing import Any

from openslides_backend.shared.filters import FilterOperator
from tests.system.base import BaseSystemTestCase

MALE, FEMALE, DIVERSE = 1, 2, 3
DELEGATES, SUBSTITUTES = 3, 4
ERFURT, WEIMAR = 1, 2

# name: group, gender, structure levels, present
PEOPLE: dict[str, tuple[int, int | None, list[int], bool]] = {
    # KV Erfurt: 4 delegates, 2 of them women. Dirk has no gender.
    "anna": (DELEGATES, FEMALE, [ERFURT], True),
    "berta": (DELEGATES, FEMALE, [ERFURT], False),
    "carl": (DELEGATES, MALE, [ERFURT], True),
    "dirk": (DELEGATES, None, [ERFURT], False),
    "frida": (SUBSTITUTES, FEMALE, [ERFURT], True),
    "max": (SUBSTITUTES, DIVERSE, [ERFURT], False),
    # KV Weimar
    "emil": (DELEGATES, MALE, [WEIMAR], True),
    "greta": (SUBSTITUTES, FEMALE, [WEIMAR], False),
}


class GrueneVoteCardFixture(BaseSystemTestCase):
    """
    Meeting 1 with the vote card and the gender quota on. Group 3 holds the
    delegates, group 4 the substitute delegates.
    """

    mu: dict[str, int]
    uid: dict[str, int]

    def setup_vote_card(self, **meeting_data: Any) -> None:
        self.create_meeting(
            meeting_data={
                "gruene_vote_card_enabled": True,
                "gruene_vote_card_gender_quota": True,
                "users_enable_vote_delegations": True,
                "users_forbid_delegator_to_vote": True,
                **meeting_data,
            }
        )
        self.set_models(
            {
                "gender/1": {"name": "male"},
                "gender/2": {"name": "female"},
                "gender/3": {"name": "diverse"},
                "gender/4": {"name": "non-binary"},
                "group/3": {
                    "name": "Delegierte",
                    "gruene_vote_card_delegate_for_meeting_id": 1,
                },
                "group/4": {
                    "meeting_id": 1,
                    "name": "Ersatzdelegierte",
                    "gruene_vote_card_substitute_for_meeting_id": 1,
                },
                "structure_level/1": {
                    "meeting_id": 1,
                    "name": "KV Erfurt",
                    "gruene_delegate_seats": 4,
                },
                "structure_level/2": {
                    "meeting_id": 1,
                    "name": "KV Weimar",
                    "gruene_delegate_seats": 1,
                },
            }
        )
        self.mu = {}
        self.uid = {}
        present = []
        for name, (group_id, gender_id, level_ids, is_present) in PEOPLE.items():
            user_id = self.create_user(name, [group_id])
            meeting_user_id = self.meeting_user_id(user_id)
            self.set_models(
                {
                    f"user/{user_id}": {
                        "first_name": name.capitalize(),
                        "last_name": "Muster",
                        "gender_id": gender_id,
                    },
                    f"meeting_user/{meeting_user_id}": {
                        "structure_level_ids": level_ids
                    },
                }
            )
            self.uid[name] = user_id
            self.mu[name] = meeting_user_id
            if is_present:
                present.append(user_id)
        self.set_models({"meeting/1": {"present_user_ids": present}})

    def meeting_user_id(self, user_id: int) -> int:
        (meeting_user_id,) = self.datastore.filter(
            "meeting_user",
            FilterOperator("user_id", "=", user_id),
            ["id"],
            lock_result=False,
        )
        return meeting_user_id

    def delegate(self, delegate: str, substitute: str) -> None:
        """Sets the delegation directly, as an admin could in the form."""
        self.set_models(
            {
                f"meeting_user/{self.mu[delegate]}": {
                    "vote_delegated_to_id": self.mu[substitute]
                }
            }
        )

    def start_poll(self) -> None:
        self.create_topic(1, 1)
        self.set_models(
            {
                "poll/1": {
                    "meeting_id": 1,
                    "content_object_id": "topic/1",
                    "title": "Abstimmung",
                    "type": "named",
                    "backend": "fast",
                    "pollmethod": "YNA",
                    "onehundred_percent_base": "YNA",
                    "sequential_number": 1,
                    "state": "started",
                }
            }
        )
