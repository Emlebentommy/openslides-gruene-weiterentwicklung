import re
from typing import Any

from psycopg import Cursor
from psycopg.rows import DictRow

from openslides_backend.migrations.base import BaseMigration

# Key of the Sherpa group "Alle Mitglieder der Gliederung".
ALL_MEMBERS = "mitglieder"

# A single role of the Sherpa test data and the group of the Sherpa import
# with exactly the same members: (pattern, unit, group). The keys follow
# gruene/sherpa/testdaten-erzeugen.py. Checked in this order.
ROLE_GROUPS: list[tuple[str, str, str]] = [
    (r"bv-vorstand", "bv", "vorstand"),
    (r"(lv-[a-z]{2})-vorstand", r"\1", "vorstand"),
    (r"(kv-.+)-vorstand", r"\1", "vorstand"),
    (r"lag-([a-z]{2})-(.+-sprecher)", r"lv-\1", r"lag-\2"),
    (r"lag-([a-z]{2})-(.+)", r"lv-\1", r"lag-\2"),
    (r"(bag-.+)", "bv", r"\1"),
]


def unit_group(unit: str) -> tuple[str, str] | None:
    """All members of a unit that the Sherpa import offers."""
    if unit == "bv" or re.fullmatch(r"lv-[a-z]{2}", unit) or unit.startswith("kv-"):
        return unit, ALL_MEMBERS
    return None


def role_group(roles: set[str]) -> tuple[str, str] | None:
    """The group with exactly the members that have any of the roles."""
    if len(roles) == 2:
        # The Sprecher*innen-Team of a BAG: the speakers and their deputies.
        for role in roles:
            match = re.fullmatch(r"bag-(.+)-stellv-sprecher", role)
            if match and roles == {f"bag-{match[1]}-sprecher", role}:
                return "bv", f"bag-{match[1]}-sprecher"
        return None
    if len(roles) != 1:
        return None
    role = next(iter(roles))
    if role.startswith("bag-") and role.endswith("-sprecher"):
        # Only a part of the Sprecher*innen-Team of a BAG.
        return None
    for pattern, unit, group in ROLE_GROUPS:
        if match := re.fullmatch(pattern, role):
            return match.expand(unit), match.expand(group)
    return None


def rule_group(conditions: Any) -> tuple[str, str] | None:
    """
    The unit and group that replace the conditions of a rule, or None if no
    group has exactly the members of the rule.
    """
    if not isinstance(conditions, list) or not conditions:
        return None
    values_by_type: dict[str, list[str]] = {}
    for condition in conditions:
        if not isinstance(condition, dict):
            return None
        kind, values = condition.get("type"), condition.get("values")
        if (
            kind not in ("unit", "role")
            or kind in values_by_type
            or not isinstance(values, list)
            or not values
        ):
            # Gender conditions, several conditions of a type, broken data.
            return None
        values_by_type[kind] = [str(value) for value in values]
    units = values_by_type.get("unit")
    if units is not None and len(units) != 1:
        return None
    if "role" not in values_by_type:
        return unit_group(units[0]) if units else None
    target = role_group(set(values_by_type["role"]))
    if target is None or (units and units[0] != target[0]):
        return None
    return target


class Migration(BaseMigration):
    """
    GRUENE (Änderungswunsch Ä7, Sherpa-Import mit Berechtigungsgruppen): A
    Sherpa rule (gruene_sherpa_rule, "Berechtigungsgruppe" in the client) no
    longer has a name and conditions, but a unit and a group of the unit from
    the Sherpa catalog: the fields name and conditions are replaced by unit
    and sherpa_group.

    Rules whose conditions have exactly the members of a group become that
    group (rule_group):
    - only a unit (Bundesverband, Landesverband, Kreisverband): all members
      of the unit;
    - one role, with or without its own unit: the group of the role, e.g.
      kv-jena-vorstand -> Kreisvorstand of the KV Jena;
    - the speakers and deputy speakers of a BAG: its Sprecher*innen-Team.
    All other rules are deleted, e.g. rules with a gender. Their participants
    keep their groups until the next synchronization.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["gruene_sherpa_rule"]

    @staticmethod
    def data_preparation(curs: Cursor[DictRow]) -> dict[str, Any] | None:
        # Before schema_diff.sql drops the column conditions.
        rows = curs.execute(
            "SELECT id, conditions FROM gruene_sherpa_rule_t"
        ).fetchall()
        return {"targets": {row["id"]: rule_group(row["conditions"]) for row in rows}}

    @staticmethod
    def data_manipulation(curs: Cursor[DictRow], stash: dict[str, Any] | None) -> None:
        for rule_id, target in (stash or {}).get("targets", {}).items():
            if target is None:
                curs.execute(
                    "DELETE FROM gruene_sherpa_rule_t WHERE id = %s", (rule_id,)
                )
            else:
                curs.execute(
                    "UPDATE gruene_sherpa_rule_t SET unit = %s, sherpa_group = %s WHERE id = %s",
                    (target[0], target[1], rule_id),
                )
