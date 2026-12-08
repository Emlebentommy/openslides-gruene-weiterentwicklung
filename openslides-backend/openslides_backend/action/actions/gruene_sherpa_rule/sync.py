"""GRUENE (Wunsch 3, Änderungswunsch Ä7): Sherpa-Import, Abgleich.

Gleicht die Teilnehmenden einer Veranstaltung mit ihren Berechtigungsgruppen
ab (die Berechnung steht in plan.py). Auslöser: „Jetzt abgleichen“ und
Speichern der Berechtigungsgruppen im Client, außerdem alle 15 Minuten der
Zeitplan auf dem Server (gruene/scripts/instanz.sh sherpa-abgleich).

Während einer laufenden Abstimmung ändert der Abgleich nichts. Ein Aufruf aus
dem Client bekommt eine Fehlermeldung, ein interner Aufruf (Zeitplan) wird
übersprungen.
"""

import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb

from ....models.models import Meeting
from ....permissions.permissions import Permissions
from ....services.sherpa import SherpaMember
from ....shared.exceptions import ActionException
from ...generics.update import UpdateAction
from ...mixins.meeting_user_helper import get_meeting_user
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ...util.typing import ActionData, ActionResultElement
from ..user.create import UserCreate
from ..user.update import UserUpdate
from ..user.user_mixins import UsernameMixin
from .checks import gruene_require_sherpa
from .meeting_user import MeetingUserGrueneSetSherpaGroups
from .plan import (
    GrueneSherpaPlan,
    gruene_compute_sync_plan,
    gruene_gender_ids,
    gruene_meeting_rules,
    gruene_member_fields,
    gruene_vote_running,
)


def gruene_username_base(member: SherpaMember) -> str:
    name = member.gruenes_netz_name or ""
    if name and not re.search(r"\s", name):
        return name
    return re.sub(r"\W", "", member.first_name + member.last_name) or (
        member.member_number
    )


def gruene_account_payload(
    member: SherpaMember, username: str, gender_ids: dict[str, int]
) -> dict[str, Any]:
    """Payload of user.create for a member without an account."""
    data: dict[str, Any] = {
        "username": username,
        **gruene_member_fields(member, gender_ids),
        "member_number": member.member_number,
        "is_active": True,
        "is_physical_person": True,
    }
    if member.sso_id:
        data["saml_id"] = member.sso_id
    return data


@register_action("meeting.gruene_sherpa_sync")
class MeetingGrueneSherpaSync(UsernameMixin, UpdateAction):
    """
    Action to synchronize the participants of a meeting with the permission
    groups of its Sherpa import. Creates missing accounts, adds and removes
    the participants managed by the import. Accounts are never deleted.
    """

    model = Meeting()
    schema = DefaultSchema(Meeting()).get_update_schema()
    permission = Permissions.User.CAN_MANAGE

    def get_meeting_id(self, instance: dict[str, Any]) -> int:
        return instance["id"]

    def prepare_action_data(self, action_data: ActionData) -> ActionData:
        self.gruene_results: dict[int, dict[str, Any]] = {}
        return super().prepare_action_data(action_data)

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        meeting_id = instance["id"]
        adapter = gruene_require_sherpa()
        if gruene_vote_running(self.datastore, meeting_id):
            if self.internal:
                self.gruene_results[meeting_id] = {"skipped": True}
                return {"id": meeting_id}
            raise ActionException(
                "Participants cannot be synchronized with Sherpa while a vote is running."
            )
        rules = gruene_meeting_rules(self.datastore, meeting_id)
        plan = gruene_compute_sync_plan(self.datastore, adapter, meeting_id, rules)
        self.gruene_execute(meeting_id, plan)
        counts = plan.counts()
        self.gruene_results[meeting_id] = counts
        instance["gruene_sherpa_synced_at"] = datetime.now(ZoneInfo("UTC"))
        instance["gruene_sherpa_sync_result"] = Jsonb(counts)
        return instance

    def gruene_execute(self, meeting_id: int, plan: GrueneSherpaPlan) -> None:
        managed: dict[int, list[int]] = {}
        if plan.new_accounts:
            gender_ids = gruene_gender_ids(self.datastore)
            usernames = self.generate_usernames(
                [gruene_username_base(account.member) for account in plan.new_accounts]
            )
            payload = [
                {
                    **gruene_account_payload(account.member, username, gender_ids),
                    "meeting_id": meeting_id,
                    "group_ids": account.group_ids,
                }
                for account, username in zip(plan.new_accounts, usernames)
            ]
            results = self.execute_other_action(UserCreate, payload) or []
            for account, result in zip(plan.new_accounts, results):
                if result and (meeting_user_id := result.get("meeting_user_id")):
                    managed[meeting_user_id] = account.group_ids

        updates: list[dict[str, Any]] = [
            {
                "id": change.user_id,
                "meeting_id": meeting_id,
                "group_ids": change.group_ids,
                **change.fill,
            }
            for change in [*plan.added, *plan.changed, *plan.removed]
        ]
        updates.extend(
            {"id": change.user_id, **change.fill}
            for change in plan.updated_silently
            if change.fill
        )
        if updates:
            self.execute_other_action(UserUpdate, updates)

        for change in [*plan.added, *plan.changed, *plan.updated_silently]:
            if not change.managed_changed:
                continue
            meeting_user_id = change.meeting_user_id or (
                get_meeting_user(self.datastore, meeting_id, change.user_id, ["id"])
                or {}
            ).get("id")
            if meeting_user_id:
                managed[meeting_user_id] = change.managed_group_ids
        if managed:
            self.execute_other_action(
                MeetingUserGrueneSetSherpaGroups,
                [
                    {"id": meeting_user_id, "gruene_sherpa_group_ids": group_ids}
                    for meeting_user_id, group_ids in sorted(managed.items())
                ],
            )

    def create_action_result_element(
        self, instance: dict[str, Any]
    ) -> ActionResultElement | None:
        return {"id": instance["id"], **self.gruene_results.get(instance["id"], {})}
