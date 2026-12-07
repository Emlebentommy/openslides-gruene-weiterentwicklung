"""GRUENE (Wunsch 3): Teilnehmende über Sherpa-Regeln, Prüfung der Regeln.

Eine Regel (gruene_sherpa_rule) hat Bedingungen und Gruppen:

    conditions: [{"type": "gender", "values": ["female"]},
                 {"type": "unit", "values": ["lv-th"]}]
    group_ids: [12]

Ein Mitglied erfüllt eine Bedingung, wenn es einen ihrer Werte hat
(ODER), und eine Regel, wenn es alle Bedingungen erfüllt (UND). Wer eine
Regel erfüllt, kommt in ihre Gruppen. Mehrere Regeln einer Veranstaltung
gelten nebeneinander (ODER). Die Werte sind Schlüssel aus dem Katalog der
Sherpa (Geschlechter, Gliederungen, Rollen).
"""

from typing import Any

from psycopg.types.json import Jsonb

from ....services.database.commands import GetManyRequest
from ....services.database.interface import Database
from ....services.sherpa import (
    CONDITION_TYPES,
    SherpaAdapter,
    SherpaCatalog,
    SherpaCondition,
    get_sherpa_adapter,
)
from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id

GRUENE_SHERPA_MAX_CONDITIONS = 20
GRUENE_SHERPA_MAX_VALUES = 500
GRUENE_SHERPA_MAX_RULES = 100

gruene_sherpa_condition_schema = {
    "type": "object",
    "properties": {
        "type": {"type": "string", "enum": list(CONDITION_TYPES)},
        "values": {
            "type": "array",
            "items": {"type": "string", "minLength": 1, "maxLength": 256},
            "minItems": 1,
            "maxItems": GRUENE_SHERPA_MAX_VALUES,
            "uniqueItems": True,
        },
    },
    "required": ["type", "values"],
    "additionalProperties": False,
}

gruene_sherpa_conditions_schema = {
    "description": "Conditions that a member must all meet.",
    "type": "array",
    "items": gruene_sherpa_condition_schema,
    "minItems": 1,
    "maxItems": GRUENE_SHERPA_MAX_CONDITIONS,
}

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


def gruene_catalog_keys(catalog: SherpaCatalog) -> dict[str, set[str]]:
    return {
        "gender": {entry["key"] for entry in catalog["genders"]},
        "unit": {entry["key"] for entry in catalog["units"]},
        "role": {entry["key"] for entry in catalog["roles"]},
    }


def gruene_check_conditions(
    adapter: SherpaAdapter, conditions: list[SherpaCondition]
) -> Jsonb:
    """Checks the values against the catalog and returns the value to store."""
    keys = gruene_catalog_keys(adapter.get_catalog())
    for condition in conditions:
        for value in condition["values"]:
            if value not in keys[condition["type"]]:
                raise ActionException(
                    "The Sherpa key {{key}} does not exist.",
                    message_args={"key": value},
                )
    return Jsonb(
        [
            {"type": condition["type"], "values": list(condition["values"])}
            for condition in conditions
        ]
    )


def gruene_check_rule_groups(
    datastore: Database, meeting_id: int, group_ids: list[int]
) -> None:
    """
    The groups must belong to the meeting. The admin group and the group for
    anonymous users are not allowed: a rule must never give admin rights.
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
                "A rule must not add participants to the admin group or the group for anonymous users."
            )


def gruene_rule_payload(rule: dict[str, Any]) -> dict[str, Any]:
    """
    Conditions and groups of a stored rule as plain lists. Rules written in
    the same request still hold the Jsonb wrapper.
    """
    conditions = rule.get("conditions")
    if isinstance(conditions, Jsonb):
        conditions = conditions.obj
    return {
        "conditions": list(conditions or []),
        "group_ids": list(rule.get("group_ids") or []),
    }
