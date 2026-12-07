"""GRUENE (Wunsch 6): Gremienadmins aus Sherpa-Rollen, Vorschau.

gruene_sherpa_committee zeigt im Formular eines Gremiums, wer über die
gewählten Rollen Admin wird und wer es nicht mehr bleibt, ohne etwas zu
ändern. Mit "roles" gilt der ungespeicherte Stand des Formulars, sonst die
gespeicherten Rollen. Mit "catalog" kommen die Rollen der Sherpa dazu.
"""

from typing import Any

import fastjsonschema

from ..action.actions.gruene_sherpa_committee.plan import (
    gruene_compute_committee_plan,
    gruene_sherpa_manager_roles_schema,
)
from ..permissions.management_levels import (
    CommitteeManagementLevel,
    OrganizationManagementLevel,
)
from ..permissions.permission_helper import (
    has_committee_management_level,
    has_organization_management_level,
)
from ..services.sherpa import get_sherpa_adapter
from ..shared.exceptions import MissingPermission
from ..shared.patterns import fqid_from_collection_and_id
from ..shared.schema import optional_id_schema, schema_version
from ..shared.util import ONE_ORGANIZATION_ID
from .base import BasePresenter
from .presenter import register_presenter

gruene_sherpa_committee_schema = fastjsonschema.compile(
    {
        "$schema": schema_version,
        "type": "object",
        "title": "gruene_sherpa_committee",
        "description": "Who would become committee admin through Sherpa roles.",
        "properties": {
            "committee_id": optional_id_schema,
            "roles": gruene_sherpa_manager_roles_schema,
            "catalog": {"type": "boolean"},
        },
        "additionalProperties": False,
    }
)


@register_presenter("gruene_sherpa_committee")
class GrueneSherpaCommittee(BasePresenter):
    """
    Returns {"available": false} if Sherpa is off. Otherwise the numbers of
    the sync, the members with one of the roles (persons; status "admin":
    already admin, "added": becomes admin, "created": gets an account and
    becomes admin) and the admins set through Sherpa that lose their admin
    rights (removed_persons).
    """

    schema = gruene_sherpa_committee_schema

    def get_result(self) -> Any:
        committee_id: int | None = self.data.get("committee_id")
        self.gruene_check_permission(committee_id)
        adapter = get_sherpa_adapter()
        if adapter is None:
            return {"available": False}
        roles = self.data.get("roles")
        if roles is None:
            roles = []
            if committee_id:
                roles = (
                    self.datastore.get(
                        fqid_from_collection_and_id("committee", committee_id),
                        ["gruene_sherpa_manager_roles"],
                        lock_result=False,
                    ).get("gruene_sherpa_manager_roles")
                    or []
                )
        plan = gruene_compute_committee_plan(
            self.datastore, adapter, committee_id, roles
        )
        added = set(plan.added)
        persons = []
        for member in plan.members:
            user_id = plan.user_id_by_member.get(member.member_number)
            entry: dict[str, Any] = {
                "member_number": member.member_number,
                "name": member.full_name,
                "status": (
                    "created"
                    if not user_id
                    else ("added" if user_id in added else "admin")
                ),
            }
            if user_id:
                entry["user_id"] = user_id
            persons.append(entry)
        result: dict[str, Any] = {
            "available": True,
            **plan.counts(),
            "persons": sorted(persons, key=lambda entry: entry["name"].casefold()),
            "removed_persons": sorted(
                (
                    {"user_id": user_id, "name": plan.names.get(user_id, "")}
                    for user_id in plan.removed
                ),
                key=lambda entry: entry["name"].casefold(),
            ),
        }
        if self.data.get("catalog"):
            result["roles"] = adapter.get_catalog()["roles"]
        return result

    def gruene_check_permission(self, committee_id: int | None) -> None:
        """
        For a committee: the right to see its admin settings (organization
        admin or committee admin of the committee or a parent). For a new
        committee: organization admin or committee admin of any committee,
        because only they can create committees.
        """
        if has_organization_management_level(
            self.datastore,
            self.user_id,
            OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION,
        ):
            return
        if committee_id:
            if has_committee_management_level(
                self.datastore, self.user_id, committee_id
            ):
                return
            raise MissingPermission(
                {
                    OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION: ONE_ORGANIZATION_ID,
                    CommitteeManagementLevel.CAN_MANAGE: committee_id,
                }
            )
        if self.user_id > 0 and self.datastore.get(
            fqid_from_collection_and_id("user", self.user_id),
            ["committee_management_ids"],
            lock_result=False,
        ).get("committee_management_ids"):
            return
        raise MissingPermission(OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION)
