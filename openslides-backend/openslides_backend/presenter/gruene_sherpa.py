"""GRUENE (Wunsch 3, Änderungswunsch Ä7): Sherpa-Import, Katalog und Vorschau.

- gruene_sherpa_catalog: Geschlechter, Gliederungen, Rollen und Gruppen der
  Sherpa für die Seite „Sherpa-Import“ im Client.
- gruene_sherpa_preview: zeigt, was ein Abgleich ändern würde, ohne etwas zu
  ändern. Mit "rules" gilt der ungespeicherte Stand der Seite, sonst die
  gespeicherten Berechtigungsgruppen.

Beide brauchen das Recht user.can_manage in der Veranstaltung.
"""

from typing import Any

import fastjsonschema

from ..action.actions.gruene_sherpa_rule.checks import (
    GRUENE_SHERPA_MAX_RULES,
    gruene_sherpa_key_schema,
)
from ..action.actions.gruene_sherpa_rule.plan import (
    GrueneSherpaChange,
    gruene_compute_sync_plan,
    gruene_meeting_rules,
    gruene_vote_running,
)
from ..permissions.permission_helper import has_perm
from ..permissions.permissions import Permissions
from ..services.sherpa import get_sherpa_adapter
from ..shared.exceptions import PermissionDenied, PresenterException
from ..shared.patterns import fqid_from_collection_and_id
from ..shared.schema import required_id_schema, schema_version
from .base import BasePresenter
from .presenter import register_presenter

gruene_sherpa_catalog_schema = fastjsonschema.compile(
    {
        "$schema": schema_version,
        "type": "object",
        "title": "gruene_sherpa_catalog",
        "description": "Genders, units, roles and groups of the member database Sherpa.",
        "properties": {"meeting_id": required_id_schema},
        "required": ["meeting_id"],
        "additionalProperties": False,
    }
)

gruene_sherpa_preview_schema = fastjsonschema.compile(
    {
        "$schema": schema_version,
        "type": "object",
        "title": "gruene_sherpa_preview",
        "description": "What a synchronization with Sherpa would change.",
        "properties": {
            "meeting_id": required_id_schema,
            "rules": {
                "type": "array",
                "maxItems": GRUENE_SHERPA_MAX_RULES,
                "items": {
                    "type": "object",
                    "properties": {
                        "unit": gruene_sherpa_key_schema,
                        "sherpa_group": gruene_sherpa_key_schema,
                        # Permission groups without groups of the meeting only
                        # count their members.
                        "group_ids": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 1},
                            "uniqueItems": True,
                        },
                    },
                    "required": ["unit", "sherpa_group", "group_ids"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["meeting_id"],
        "additionalProperties": False,
    }
)


class GrueneSherpaPresenterMixin(BasePresenter):
    def gruene_check_permission(self, meeting_id: int) -> None:
        self.datastore.get(
            fqid_from_collection_and_id("meeting", meeting_id),
            ["id"],
            lock_result=False,
        )
        if not has_perm(
            self.datastore, self.user_id, Permissions.User.CAN_MANAGE, meeting_id
        ):
            raise PermissionDenied(
                f"You are not allowed to perform presenter {self.gruene_name}. "
                f"Missing permission: {Permissions.User.CAN_MANAGE}"
            )

    gruene_name = ""


@register_presenter("gruene_sherpa_catalog")
class GrueneSherpaCatalog(GrueneSherpaPresenterMixin):
    """Returns the catalog or {"available": false} if Sherpa is off."""

    schema = gruene_sherpa_catalog_schema
    gruene_name = "gruene_sherpa_catalog"

    def get_result(self) -> Any:
        self.gruene_check_permission(self.data["meeting_id"])
        adapter = get_sherpa_adapter()
        if adapter is None:
            return {"available": False}
        return {"available": True, **adapter.get_catalog()}


@register_presenter("gruene_sherpa_preview")
class GrueneSherpaPreview(GrueneSherpaPresenterMixin):
    """
    Returns the numbers of a synchronization and the persons behind them:
    created (new accounts), added, changed, removed, unchanged. rule_members
    is the number of members per permission group.
    """

    schema = gruene_sherpa_preview_schema
    gruene_name = "gruene_sherpa_preview"

    def get_result(self) -> Any:
        meeting_id = self.data["meeting_id"]
        self.gruene_check_permission(meeting_id)
        adapter = get_sherpa_adapter()
        if adapter is None:
            raise PresenterException("Sherpa is not connected.")
        rules = self.data.get("rules")
        if rules is None:
            rules = gruene_meeting_rules(self.datastore, meeting_id)
        plan = gruene_compute_sync_plan(self.datastore, adapter, meeting_id, rules)

        def person(change: GrueneSherpaChange) -> dict[str, Any]:
            return {
                "user_id": change.user_id,
                "name": change.name,
                "added_group_ids": sorted(
                    set(change.group_ids) - set(change.previous_group_ids)
                ),
                "removed_group_ids": sorted(
                    set(change.previous_group_ids) - set(change.group_ids)
                ),
            }

        def by_name(entry: dict[str, Any]) -> str:
            return entry["name"].casefold()

        return {
            **plan.counts(),
            "vote_running": gruene_vote_running(self.datastore, meeting_id),
            "rule_members": plan.rule_members,
            "created_persons": sorted(
                (
                    {
                        "name": account.member.full_name,
                        "member_number": account.member.member_number,
                        "added_group_ids": account.group_ids,
                    }
                    for account in plan.new_accounts
                ),
                key=by_name,
            ),
            "added_persons": sorted(map(person, plan.added), key=by_name),
            "changed_persons": sorted(map(person, plan.changed), key=by_name),
            "removed_persons": sorted(map(person, plan.removed), key=by_name),
        }
