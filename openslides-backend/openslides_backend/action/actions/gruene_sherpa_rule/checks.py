"""GRUENE (Wunsch 3, Änderungswunsch Ä7): Sherpa-Import, Prüfung der
Berechtigungsgruppen.

Eine Berechtigungsgruppe (Sammlung gruene_sherpa_rule) besteht aus einer
Gliederung und einer Gruppe dieser Gliederung in Sherpa. Sie bekommt Gruppen
der Veranstaltung:

    unit: "kv-jena"
    sherpa_group: "vorstand"
    group_ids: [12]

Wer in Sherpa zur Gruppe der Gliederung gehört, kommt in die Gruppen der
Veranstaltung. Mehrere Berechtigungsgruppen einer Veranstaltung gelten
nebeneinander (ODER). Gliederung und Gruppe sind Schlüssel aus dem Katalog
der Sherpa (units, groups).
"""

from typing import Any

from ....services.database.commands import GetManyRequest
from ....services.database.interface import Database
from ....services.sherpa import SherpaAdapter, get_sherpa_adapter
from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id

GRUENE_SHERPA_MAX_RULES = 100

gruene_sherpa_key_schema = {"type": "string", "minLength": 1, "maxLength": 256}

gruene_sherpa_group_ids_schema = {
    "description": "The groups that the members get.",
    "type": "array",
    "items": {"type": "integer", "minimum": 1},
    "minItems": 1,
    "uniqueItems": True,
}


def gruene_require_sherpa() -> SherpaAdapter:
    adapter = get_sherpa_adapter()
    if adapter is None:
        raise ActionException("Sherpa is not connected.")
    return adapter


def gruene_check_sherpa_group(adapter: SherpaAdapter, unit: str, group: str) -> None:
    """The group of the unit must be in the catalog."""
    if not any(
        entry["unit"] == unit and entry["key"] == group
        for entry in adapter.get_catalog()["groups"]
    ):
        raise ActionException(
            "The Sherpa group {{group}} of the unit {{unit}} does not exist.",
            message_args={"group": group, "unit": unit},
        )


def gruene_check_rule_groups(
    datastore: Database, meeting_id: int, group_ids: list[int]
) -> None:
    """
    The groups must belong to the meeting. The admin group and the group for
    anonymous users are not allowed: the Sherpa import must never give admin
    rights.
    """
    meeting = datastore.get(
        fqid_from_collection_and_id("meeting", meeting_id),
        ["admin_group_id", "anonymous_group_id"],
        lock_result=False,
    )
    forbidden = {meeting.get("admin_group_id"), meeting.get("anonymous_group_id")}
    groups = datastore.get_many(
        [GetManyRequest("group", group_ids, ["meeting_id"])], lock_result=False
    ).get("group", {})
    for group_id in group_ids:
        group = groups.get(group_id)
        if not group or group.get("meeting_id") != meeting_id:
            raise ActionException(
                "The group {{id}} does not belong to this meeting.",
                message_args={"id": group_id},
            )
        if group_id in forbidden:
            raise ActionException(
                "A permission group must not add participants to the admin group or the group for anonymous users."
            )


def gruene_rule_payload(rule: dict[str, Any]) -> dict[str, Any]:
    """Unit, Sherpa group and groups of a stored permission group."""
    return {
        "unit": rule.get("unit") or "",
        "sherpa_group": rule.get("sherpa_group") or "",
        "group_ids": list(rule.get("group_ids") or []),
    }
