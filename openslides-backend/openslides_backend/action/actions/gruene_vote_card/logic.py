"""GRUENE (Wunsch 8): Stimmkarte, Regeln für Übertragen und Zurückholen.

Delegierte und Ersatzdelegierte sind die Mitglieder der Gruppen, die die
Veranstaltung dafür festlegt (meeting/gruene_vote_card_delegate_group_ids und
meeting/gruene_vote_card_substitute_group_ids). Wer in beiden ist, zählt als
delegiert. Die Gliederung einer Person ist ihre Gliederungsebene
(meeting_user/structure_level_ids).

Jede delegierte Person hat eine Stimmkarte. Übertragen heißt: Ihre Stimme geht
per Stimmrechtsübertragung (meeting_user/vote_delegated_to_id) an eine
ersatzdelegierte Person derselben Gliederung. Der Abstimmungsdienst bleibt
unverändert: Die Ersatzperson stimmt für die delegierte Person und muss dafür
anwesend sein.

Die Aktionen (transfer.py) und der Presenter gruene_vote_card nutzen die
Regeln aus dieser Datei. So bietet die Seite „Stimmkarte“ genau das an, was die
Aktionen erlauben.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from ....services.database.commands import GetManyRequest
from ....services.database.interface import Database
from ....shared.patterns import fqid_from_collection_and_id

# Name of the default gender that counts as "weiblich" for the quota. The
# default genders (ids 1 to 4) cannot be renamed or deleted.
GRUENE_FEMALE_GENDER_NAME = "female"

ROLE_DELEGATE = "delegate"
ROLE_SUBSTITUTE = "substitute"

# Why a transfer or taking back is not possible. The presenter returns the
# keys, the actions the messages.
PROBLEM_DISABLED = "disabled"
PROBLEM_DELEGATIONS_DISABLED = "delegations_disabled"
PROBLEM_POLL_RUNNING = "poll_running"
PROBLEM_NOT_DELEGATE = "not_delegate"
PROBLEM_TRANSFERRED = "transferred"
PROBLEM_NOT_TRANSFERRED = "not_transferred"
PROBLEM_HOLDS_CARD = "holds_card"
PROBLEM_STRUCTURE_LEVEL = "structure_level"
PROBLEM_NOT_SUBSTITUTE = "not_substitute"
PROBLEM_OTHER_STRUCTURE_LEVEL = "other_structure_level"
PROBLEM_SUBSTITUTE_HOLDS_CARD = "substitute_holds_card"
PROBLEM_SUBSTITUTE_DELEGATED = "substitute_delegated"
PROBLEM_QUOTA = "quota"

GRUENE_VOTE_CARD_MESSAGES = {
    PROBLEM_DISABLED: "The vote card is not enabled in this meeting.",
    PROBLEM_DELEGATIONS_DISABLED: "Vote delegation is not enabled in this meeting.",
    PROBLEM_POLL_RUNNING: "While a vote is running, vote cards cannot be transferred or taken back.",
    PROBLEM_NOT_DELEGATE: "Only delegates have a vote card.",
    PROBLEM_TRANSFERRED: "The vote card is already transferred. Take it back first.",
    PROBLEM_NOT_TRANSFERRED: "The vote card is not transferred.",
    PROBLEM_HOLDS_CARD: "Delegates who hold the vote card of another person cannot transfer their own.",
    PROBLEM_STRUCTURE_LEVEL: "To transfer the vote card, the delegate needs exactly one structure level.",
    PROBLEM_NOT_SUBSTITUTE: "The vote card can only be transferred to a substitute delegate.",
    PROBLEM_OTHER_STRUCTURE_LEVEL: "The substitute delegate belongs to another structure level.",
    PROBLEM_SUBSTITUTE_HOLDS_CARD: "The substitute delegate already holds a vote card.",
    PROBLEM_SUBSTITUTE_DELEGATED: "The substitute delegate has transferred their own vote and cannot receive a vote card.",
    PROBLEM_QUOTA: "The minimum gender quota does not allow this transfer: at least half of the vote cards of the structure level must stay with women.",
}

GRUENE_VOTE_CARD_MEETING_FIELDS = [
    "gruene_vote_card_enabled",
    "gruene_vote_card_gender_quota",
    "gruene_vote_card_delegate_group_ids",
    "gruene_vote_card_substitute_group_ids",
    "users_enable_vote_delegations",
    "users_forbid_delegator_to_vote",
    "poll_ids",
    "structure_level_ids",
    "present_user_ids",
]

MEETING_USER_FIELDS = [
    "user_id",
    "structure_level_ids",
    "vote_delegated_to_id",
    "vote_delegations_from_ids",
]


@dataclass
class GrueneVoteCardPerson:
    meeting_user_id: int
    user_id: int
    # None for people outside both groups who hold or gave a vote card, e.g.
    # because an admin set the delegation by hand.
    role: str | None
    structure_level_ids: list[int]
    vote_delegated_to_id: int | None
    vote_delegations_from_ids: list[int]
    name: str = ""
    gender: str | None = None
    female: bool = False
    present: bool = False


@dataclass
class GrueneVoteCardContext:
    meeting_id: int
    enabled: bool
    gender_quota: bool
    delegations_enabled: bool
    forbid_delegator_to_vote: bool
    groups_configured: bool
    poll_running: bool
    persons: dict[int, GrueneVoteCardPerson] = field(default_factory=dict)
    structure_levels: dict[int, dict[str, Any]] = field(default_factory=dict)

    def role_members(self) -> Iterable[GrueneVoteCardPerson]:
        return (person for person in self.persons.values() if person.role)

    def members_of_level(self, level_id: int) -> list[GrueneVoteCardPerson]:
        return [
            person
            for person in self.role_members()
            if level_id in person.structure_level_ids
        ]

    def delegates_of_level(self, level_id: int) -> list[GrueneVoteCardPerson]:
        return [
            person
            for person in self.members_of_level(level_id)
            if person.role == ROLE_DELEGATE
        ]

    def holder(self, delegate: GrueneVoteCardPerson) -> GrueneVoteCardPerson | None:
        """The person who votes with the vote card of the delegate."""
        if delegate.vote_delegated_to_id:
            return self.persons.get(delegate.vote_delegated_to_id)
        return delegate

    def female_holders(self, level_id: int) -> int:
        return sum(
            1
            for delegate in self.delegates_of_level(level_id)
            if (holder := self.holder(delegate)) and holder.female
        )


def gruene_required_female(vote_cards: int) -> int:
    """At least half of the vote cards, rounded up: 2 of 3, 2 of 4."""
    return (vote_cards + 1) // 2


def gruene_vote_card_context(
    datastore: Database, meeting_id: int, lock_result: bool = True
) -> GrueneVoteCardContext:
    meeting = datastore.get(
        fqid_from_collection_and_id("meeting", meeting_id),
        GRUENE_VOTE_CARD_MEETING_FIELDS,
        lock_result=lock_result,
    )
    delegate_group_ids = meeting.get("gruene_vote_card_delegate_group_ids") or []
    substitute_group_ids = meeting.get("gruene_vote_card_substitute_group_ids") or []
    poll_ids = meeting.get("poll_ids") or []
    level_ids = meeting.get("structure_level_ids") or []
    requests = []
    if delegate_group_ids or substitute_group_ids:
        requests.append(
            GetManyRequest(
                "group",
                [*delegate_group_ids, *substitute_group_ids],
                ["meeting_user_ids"],
            )
        )
    if poll_ids:
        requests.append(GetManyRequest("poll", poll_ids, ["state"]))
    if level_ids:
        requests.append(
            GetManyRequest(
                "structure_level", level_ids, ["name", "color", "gruene_delegate_seats"]
            )
        )
    data = datastore.get_many(requests, lock_result=lock_result) if requests else {}
    groups = data.get("group", {})
    context = GrueneVoteCardContext(
        meeting_id=meeting_id,
        enabled=bool(meeting.get("gruene_vote_card_enabled")),
        gender_quota=bool(meeting.get("gruene_vote_card_gender_quota")),
        delegations_enabled=bool(meeting.get("users_enable_vote_delegations")),
        forbid_delegator_to_vote=bool(meeting.get("users_forbid_delegator_to_vote")),
        groups_configured=bool(delegate_group_ids),
        poll_running=any(
            poll.get("state") == "started" for poll in data.get("poll", {}).values()
        ),
        structure_levels={
            level_id: level
            for level_id, level in data.get("structure_level", {}).items()
        },
    )

    # Delegates win over substitutes.
    roles: dict[int, str] = {}
    for role, group_ids in (
        (ROLE_SUBSTITUTE, substitute_group_ids),
        (ROLE_DELEGATE, delegate_group_ids),
    ):
        for group_id in group_ids:
            for meeting_user_id in (
                groups.get(group_id, {}).get("meeting_user_ids") or []
            ):
                roles[meeting_user_id] = role

    meeting_users = _get_meeting_users(datastore, list(roles), lock_result)
    # People outside the groups who hold or gave a vote card.
    others = {
        other_id
        for meeting_user in meeting_users.values()
        for other_id in [
            meeting_user.get("vote_delegated_to_id"),
            *(meeting_user.get("vote_delegations_from_ids") or []),
        ]
        if other_id and other_id not in meeting_users
    }
    meeting_users.update(_get_meeting_users(datastore, list(others), lock_result))

    user_ids = [mu["user_id"] for mu in meeting_users.values() if mu.get("user_id")]
    users = (
        datastore.get_many(
            [
                GetManyRequest(
                    "user",
                    user_ids,
                    ["title", "first_name", "last_name", "username", "gender_id"],
                )
            ],
            lock_result=False,
        ).get("user", {})
        if user_ids
        else {}
    )
    genders = {
        gender_id: gender.get("name")
        for gender_id, gender in datastore.get_all(
            "gender", ["name"], lock_result=False
        ).items()
    }
    present = set(meeting.get("present_user_ids") or [])
    for meeting_user_id, meeting_user in meeting_users.items():
        user_id = meeting_user.get("user_id") or 0
        user = users.get(user_id, {})
        gender = genders.get(user.get("gender_id") or 0)
        context.persons[meeting_user_id] = GrueneVoteCardPerson(
            meeting_user_id=meeting_user_id,
            user_id=user_id,
            role=roles.get(meeting_user_id),
            structure_level_ids=meeting_user.get("structure_level_ids") or [],
            vote_delegated_to_id=meeting_user.get("vote_delegated_to_id"),
            vote_delegations_from_ids=meeting_user.get("vote_delegations_from_ids")
            or [],
            name=gruene_person_name(user),
            gender=gender,
            female=gender == GRUENE_FEMALE_GENDER_NAME,
            present=user_id in present,
        )
    return context


def _get_meeting_users(
    datastore: Database, meeting_user_ids: list[int], lock_result: bool
) -> dict[int, dict[str, Any]]:
    if not meeting_user_ids:
        return {}
    return dict(
        datastore.get_many(
            [GetManyRequest("meeting_user", meeting_user_ids, MEETING_USER_FIELDS)],
            lock_result=lock_result,
        ).get("meeting_user", {})
    )


def gruene_person_name(user: dict[str, Any]) -> str:
    name = " ".join(
        part.strip()
        for part in (user.get("title"), user.get("first_name"), user.get("last_name"))
        if part and part.strip()
    )
    return name or user.get("username") or ""


def gruene_delegate_problem(
    context: GrueneVoteCardContext, delegate_id: int
) -> str | None:
    """What keeps the delegate from transferring, whoever the substitute is."""
    if not context.enabled:
        return PROBLEM_DISABLED
    if not context.delegations_enabled:
        return PROBLEM_DELEGATIONS_DISABLED
    if context.poll_running:
        return PROBLEM_POLL_RUNNING
    delegate = context.persons.get(delegate_id)
    if delegate is None or delegate.role != ROLE_DELEGATE:
        return PROBLEM_NOT_DELEGATE
    if delegate.vote_delegated_to_id:
        return PROBLEM_TRANSFERRED
    if delegate.vote_delegations_from_ids:
        return PROBLEM_HOLDS_CARD
    if len(delegate.structure_level_ids) != 1:
        return PROBLEM_STRUCTURE_LEVEL
    return None


def gruene_transfer_problem(
    context: GrueneVoteCardContext, delegate_id: int, substitute_id: int
) -> str | None:
    if problem := gruene_delegate_problem(context, delegate_id):
        return problem
    delegate = context.persons[delegate_id]
    substitute = context.persons.get(substitute_id)
    if substitute is None or substitute.role != ROLE_SUBSTITUTE:
        return PROBLEM_NOT_SUBSTITUTE
    level_id = delegate.structure_level_ids[0]
    if level_id not in substitute.structure_level_ids:
        return PROBLEM_OTHER_STRUCTURE_LEVEL
    if substitute.vote_delegations_from_ids:
        return PROBLEM_SUBSTITUTE_HOLDS_CARD
    if substitute.vote_delegated_to_id:
        return PROBLEM_SUBSTITUTE_DELEGATED
    if context.gender_quota and not gruene_quota_allows(
        context, level_id, delegate, substitute
    ):
        return PROBLEM_QUOTA
    return None


def gruene_quota_allows(
    context: GrueneVoteCardContext,
    level_id: int,
    delegate: GrueneVoteCardPerson,
    substitute: GrueneVoteCardPerson,
) -> bool:
    """
    The transfer is allowed if afterwards at least half of the vote cards of
    the structure level are with women, or if the number of women does not
    go down (e.g. from a woman to a woman, or when there are too few women
    anyway).
    """
    before = context.female_holders(level_id)
    after = before - int(delegate.female) + int(substitute.female)
    vote_cards = len(context.delegates_of_level(level_id))
    return after >= before or after >= gruene_required_female(vote_cards)


def gruene_revoke_problem(
    context: GrueneVoteCardContext, delegate_id: int
) -> str | None:
    """Taking back is always possible, except while a vote is running."""
    if not context.enabled:
        return PROBLEM_DISABLED
    if context.poll_running:
        return PROBLEM_POLL_RUNNING
    delegate = context.persons.get(delegate_id)
    if delegate is None or delegate.role != ROLE_DELEGATE:
        return PROBLEM_NOT_DELEGATE
    if not delegate.vote_delegated_to_id:
        return PROBLEM_NOT_TRANSFERRED
    return None
