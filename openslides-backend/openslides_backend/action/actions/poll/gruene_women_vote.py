"""
GRUENE: Frauenvotum (Weiterentwicklungen II).

Bei einem Frauenvotum (poll/gruene_women_vote) stimmen nur Frauen der
stimmberechtigten Gruppen ab. Es zählt die Person, die abstimmt: bei einer
übertragenen Stimme die Person, die die Stimme hält. Der Abstimmungsdienst
lehnt alle anderen Stimmen ab (openslides-vote-service/vote/gruene_women_vote.go).
"""

from collections.abc import Iterable
from typing import Any

from ....services.database.commands import GetManyRequest
from ....services.database.interface import Database
from ....shared.patterns import fqid_from_collection_and_id
from ..speaker.gruene_speech_box import GRUENE_FEMALE_GENDER_NAME


def gruene_female_user_ids(datastore: Database, user_ids: Iterable[int]) -> set[int]:
    """The users among user_ids whose gender is female."""
    users = (
        datastore.get_many(
            [GetManyRequest("user", list(set(user_ids)), ["gender_id"])],
            lock_result=False,
        ).get("user", {})
        if user_ids
        else {}
    )
    gender_ids = {
        gender_id for user in users.values() if (gender_id := user.get("gender_id"))
    }
    if not gender_ids:
        return set()
    genders = datastore.get_many(
        [GetManyRequest("gender", list(gender_ids), ["name"])], lock_result=False
    ).get("gender", {})
    female_gender_ids = {
        gender_id
        for gender_id, gender in genders.items()
        if gender.get("name") == GRUENE_FEMALE_GENDER_NAME
    }
    return {
        user_id
        for user_id, user in users.items()
        if user.get("gender_id") in female_gender_ids
    }


def gruene_women_vote_entitled_users(
    datastore: Database, poll_id: int, entitled_users: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    With a women's vote, only the entitled users whose vote a woman can cast:
    women who may vote themselves and those who delegated their vote to a
    woman. Who voted stays in the list, since only women can vote.

    entitled_users are those of StopControl.get_entitled_users, where
    vote_delegated_to_user_id is only set with vote delegations switched on.
    """
    poll = datastore.get(
        fqid_from_collection_and_id("poll", poll_id),
        ["gruene_women_vote", "meeting_id"],
        lock_result=False,
    )
    if not poll.get("gruene_women_vote"):
        return entitled_users
    meeting = datastore.get(
        fqid_from_collection_and_id("meeting", poll["meeting_id"]),
        ["users_forbid_delegator_to_vote"],
        lock_result=False,
    )
    forbid_delegator_to_vote = bool(meeting.get("users_forbid_delegator_to_vote"))
    female = gruene_female_user_ids(
        datastore,
        [entry["user_id"] for entry in entitled_users]
        + [
            delegate
            for entry in entitled_users
            if (delegate := entry.get("vote_delegated_to_user_id"))
        ],
    )
    result = []
    for entry in entitled_users:
        delegate = entry.get("vote_delegated_to_user_id")
        votes_self = not (delegate and forbid_delegator_to_vote)
        if (
            entry.get("voted")
            or (votes_self and entry["user_id"] in female)
            or (delegate and delegate in female)
        ):
            result.append(entry)
    return result
