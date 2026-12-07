"""GRUENE (Wunsch 6): Gremienadmins aus Sherpa-Rollen, Plan eines Abgleichs.

Die Aktion committee.gruene_sherpa_sync führt den Plan aus, der Presenter
gruene_sherpa_committee zeigt ihn vorher an. Beide nutzen diese Berechnung.

- gewünscht: die Konten aller Mitglieder mit mindestens einer der Rollen.
- über Sherpa gesetzt (committee/gruene_sherpa_manager_ids): Admins, die der
  Abgleich gesetzt hat und die noch Admins sind.
- von Hand gesetzt: alle anderen Admins. Sie bleiben immer Admins.
- Admins danach = von Hand gesetzte und gewünschte.
- Über Sherpa gesetzt danach = gewünschte, die nicht von Hand gesetzt sind.

Mitglieder ohne Konto bekommen eins, die Zuordnung von Mitglied und Konto ist
dieselbe wie beim Abgleich der Veranstaltungen (Wunsch 3).
"""

from dataclasses import dataclass, field
from typing import Any

from ....permissions.management_levels import (
    CommitteeManagementLevel,
    OrganizationManagementLevel,
)
from ....permissions.permission_helper import (
    has_committee_management_level,
    has_organization_management_level,
)
from ....services.database.interface import Database
from ....services.sherpa import SherpaAdapter, SherpaMember
from ....shared.exceptions import ActionException, MissingPermission
from ....shared.filters import FilterOperator
from ....shared.patterns import fqid_from_collection_and_id
from ....shared.util import ONE_ORGANIZATION_FQID, ONE_ORGANIZATION_ID
from ..gruene_sherpa_rule.plan import (
    gruene_fill_fields,
    gruene_find_users,
    gruene_gender_ids,
    gruene_match_users,
    gruene_user_name,
)

GRUENE_SHERPA_MAX_MANAGER_ROLES = 50

gruene_sherpa_manager_roles_schema = {
    "description": "Keys of Sherpa roles. Members with one of these roles become committee admins.",
    "type": "array",
    "items": {"type": "string", "minLength": 1, "maxLength": 256},
    "maxItems": GRUENE_SHERPA_MAX_MANAGER_ROLES,
    "uniqueItems": True,
}


@dataclass
class GrueneCommitteePlan:
    # Members with one of the roles, sorted by member number.
    members: list[SherpaMember] = field(default_factory=list)
    # Members without an account. The sync creates one that becomes admin.
    new_accounts: list[SherpaMember] = field(default_factory=list)
    # Existing accounts that become admins.
    added: list[int] = field(default_factory=list)
    # Admins set through Sherpa that lose their admin rights.
    removed: list[int] = field(default_factory=list)
    # Accounts with one of the roles that already are admins.
    unchanged: list[int] = field(default_factory=list)
    # Admins and admins set through Sherpa after the sync, without the
    # accounts the sync creates.
    manager_ids: list[int] = field(default_factory=list)
    managed_ids: list[int] = field(default_factory=list)
    # Account per member number, only for members with an account.
    user_id_by_member: dict[str, int] = field(default_factory=dict)
    # Empty account fields that Sherpa fills, per user id.
    fill: dict[int, dict[str, Any]] = field(default_factory=dict)
    # Names of the accounts in added, removed and unchanged.
    names: dict[int, str] = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        return {
            "members": len(self.members),
            "created": len(self.new_accounts),
            "added": len(self.added),
            "removed": len(self.removed),
            "unchanged": len(self.unchanged),
        }


def gruene_check_roles(adapter: SherpaAdapter, roles: list[str]) -> None:
    keys = {entry["key"] for entry in adapter.get_catalog()["roles"]}
    for role in roles:
        if role not in keys:
            raise ActionException(
                "The Sherpa role {{key}} does not exist.",
                message_args={"key": role},
            )


def gruene_check_manager_permission(
    datastore: Database, user_id: int, committee_id: int
) -> None:
    """
    Whoever may change the admins of a committee may also bind them to Sherpa
    roles. Same check as committee.update for manager_ids.
    """
    if has_organization_management_level(
        datastore, user_id, OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION
    ):
        return
    committee = datastore.get(
        fqid_from_collection_and_id("committee", committee_id),
        ["parent_id"],
        lock_result=False,
    )
    organization = datastore.get(
        ONE_ORGANIZATION_FQID,
        ["restrict_editing_same_level_committee_admins"],
        lock_result=False,
    )
    check_id = committee_id
    if organization.get("restrict_editing_same_level_committee_admins"):
        if not (parent_id := committee.get("parent_id")):
            raise MissingPermission(OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION)
        check_id = parent_id
    if not has_committee_management_level(datastore, user_id, check_id):
        raise MissingPermission(
            {
                OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION: ONE_ORGANIZATION_ID,
                CommitteeManagementLevel.CAN_MANAGE: check_id,
            }
        )


def gruene_compute_committee_plan(
    datastore: Database,
    adapter: SherpaAdapter | None,
    committee_id: int | None,
    roles: list[str],
) -> GrueneCommitteePlan:
    """
    Without committee_id (a committee that does not exist yet) there are no
    admins so far. Without adapter or roles nobody has one of the roles.
    """
    plan = GrueneCommitteePlan()
    committee: dict[str, Any] = {}
    if committee_id:
        committee = datastore.get(
            fqid_from_collection_and_id("committee", committee_id),
            ["manager_ids", "gruene_sherpa_manager_ids"],
            lock_result=False,
        )
    current = set(committee.get("manager_ids") or [])
    managed = set(committee.get("gruene_sherpa_manager_ids") or []) & current
    manual = current - managed

    if adapter and roles:
        found = adapter.find_members([{"type": "role", "values": list(roles)}])
        plan.members = sorted(found, key=lambda member: member.member_number)
    users = gruene_find_users(datastore, plan.members)
    plan.user_id_by_member = gruene_match_users(users, plan.members)
    used_numbers = {
        u["member_number"] for u in users.values() if u.get("member_number")
    }
    gender_ids = gruene_gender_ids(datastore) if plan.members else {}

    desired: set[int] = set()
    for member in plan.members:
        user_id = plan.user_id_by_member.get(member.member_number)
        if not user_id:
            plan.new_accounts.append(member)
        elif user_id not in desired:
            desired.add(user_id)
            if fill := gruene_fill_fields(
                users[user_id], member, gender_ids, used_numbers
            ):
                plan.fill[user_id] = fill

    plan.added = sorted(desired - current)
    plan.removed = sorted(managed - desired)
    plan.unchanged = sorted(desired & current)
    plan.manager_ids = sorted(manual | desired)
    plan.managed_ids = sorted(desired - manual)

    if plan.removed:
        users.update(
            datastore.filter(
                "user",
                FilterOperator("id", "in", plan.removed),
                ["username", "first_name", "last_name"],
                lock_result=False,
            )
        )
    plan.names = {
        user_id: gruene_user_name(users.get(user_id, {}))
        for user_id in [*plan.added, *plan.removed, *plan.unchanged]
    }
    return plan
