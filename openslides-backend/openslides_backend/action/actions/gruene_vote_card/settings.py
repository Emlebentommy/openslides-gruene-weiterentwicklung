"""GRUENE (Wunsch 8): Stimmkarte, Prüfungen in Upstream-Aktionen.

- meeting.update: Die Gruppen der Delegierten und der Ersatzdelegierten
  gehören zur Veranstaltung, und keine Gruppe ist beides.
- user.update_self: Ist die Stimmkarte eingeschaltet, übertragen Delegierte
  und Ersatzdelegierte nur über die Seite „Stimmkarte“. Sonst könnte jemand
  mit dem Recht „Eigene Stimmrechtsübertragung bearbeiten“ die Quote und die
  Sperre während einer Abstimmung umgehen.

Hier stehen keine Aktionsklassen, damit die Upstream-Aktionen diese Datei ohne
zirkuläre Importe laden können.
"""

from typing import Any

from ....services.database.commands import GetManyRequest
from ....services.database.interface import Database
from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id
from ...mixins.meeting_user_helper import get_meeting_user

GRUENE_VOTE_CARD_GROUP_FIELDS = (
    "gruene_vote_card_delegate_group_ids",
    "gruene_vote_card_substitute_group_ids",
)


def gruene_vote_card_check_meeting_update(
    datastore: Database, instance: dict[str, Any]
) -> None:
    if not any(field in instance for field in GRUENE_VOTE_CARD_GROUP_FIELDS):
        return
    meeting_id = instance["id"]
    current = datastore.get(
        fqid_from_collection_and_id("meeting", meeting_id),
        list(GRUENE_VOTE_CARD_GROUP_FIELDS),
        lock_result=False,
    )
    delegate_ids, substitute_ids = (
        set((instance[field] if field in instance else current.get(field)) or [])
        for field in GRUENE_VOTE_CARD_GROUP_FIELDS
    )
    if delegate_ids & substitute_ids:
        raise ActionException(
            "A group cannot be the group of the delegates and of the substitute delegates at the same time."
        )
    new_ids = [
        group_id
        for field in GRUENE_VOTE_CARD_GROUP_FIELDS
        for group_id in instance.get(field) or []
    ]
    if not new_ids:
        return
    groups = datastore.get_many(
        [GetManyRequest("group", new_ids, ["meeting_id"])], lock_result=False
    ).get("group", {})
    if any(
        groups.get(group_id, {}).get("meeting_id") != meeting_id for group_id in new_ids
    ):
        raise ActionException("The groups of the vote card must belong to the meeting.")


def gruene_vote_card_check_self_delegation(
    datastore: Database, instance: dict[str, Any]
) -> None:
    meeting_id = instance.get("meeting_id")
    if not meeting_id or not (
        "vote_delegated_to_id" in instance or "vote_delegations_from_ids" in instance
    ):
        return
    meeting = datastore.get(
        fqid_from_collection_and_id("meeting", meeting_id),
        ["gruene_vote_card_enabled", *GRUENE_VOTE_CARD_GROUP_FIELDS],
        lock_result=False,
    )
    if not meeting.get("gruene_vote_card_enabled"):
        return
    role_group_ids = {
        group_id
        for field in GRUENE_VOTE_CARD_GROUP_FIELDS
        for group_id in meeting.get(field) or []
    }
    meeting_user = (
        get_meeting_user(
            datastore,
            meeting_id,
            instance["id"],
            ["group_ids", "vote_delegated_to_id", "vote_delegations_from_ids"],
        )
        or {}
    )
    if not role_group_ids & set(meeting_user.get("group_ids") or []):
        return
    changes_to = "vote_delegated_to_id" in instance and instance[
        "vote_delegated_to_id"
    ] != meeting_user.get("vote_delegated_to_id")
    changes_from = "vote_delegations_from_ids" in instance and set(
        instance["vote_delegations_from_ids"] or []
    ) != set(meeting_user.get("vote_delegations_from_ids") or [])
    if changes_to or changes_from:
        raise ActionException(
            "Delegates and substitute delegates transfer vote cards on the page Vote card."
        )
