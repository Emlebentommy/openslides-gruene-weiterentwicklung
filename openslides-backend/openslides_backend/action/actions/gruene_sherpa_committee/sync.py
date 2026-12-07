"""GRUENE (Wunsch 6): Gremienadmins aus Sherpa-Rollen, Abgleich.

Ein Gremium kann seine Admins an Rollen der Sherpa binden, z. B. die BAG
Europa an „Sprecher*innen BAG Europa“ und „stellv. Sprecher*innen BAG
Europa“. Der Abgleich macht alle Mitglieder mit einer dieser Rollen zu
Admins des Gremiums und nimmt Admins, die er selbst gesetzt hat, wieder weg,
sobald sie keine der Rollen mehr haben. Von Hand gesetzte Admins bleiben.
Die Berechnung steht in plan.py.

Auslöser: Speichern des Gremiums im Client, „Jetzt abgleichen“ und alle 15
Minuten der Zeitplan auf dem Server (gruene/scripts/instanz.sh
sherpa-abgleich).
"""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from ....models.models import Committee
from ....services.sherpa import get_sherpa_adapter
from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...mixins.archived_meeting_check_mixin import CheckForArchivedMeetingMixin
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ...util.typing import ActionData, ActionResultElement
from ..gruene_sherpa_rule.plan import gruene_gender_ids
from ..gruene_sherpa_rule.sync import gruene_account_payload, gruene_username_base
from ..user.create import UserCreate
from ..user.update import UserUpdate
from ..user.user_mixins import UsernameMixin
from .plan import (
    gruene_check_manager_permission,
    gruene_check_roles,
    gruene_compute_committee_plan,
    gruene_sherpa_manager_roles_schema,
)


@register_action("committee.gruene_sherpa_sync")
class CommitteeGrueneSherpaSync(
    UsernameMixin, CheckForArchivedMeetingMixin, UpdateAction
):
    """
    Action to bind the admins of a committee to Sherpa roles and to
    synchronize them. With gruene_sherpa_manager_roles the roles are stored
    first. Creates missing accounts, never deletes accounts.
    """

    model = Committee()
    schema = DefaultSchema(Committee()).get_update_schema(
        additional_optional_fields={
            "gruene_sherpa_manager_roles": gruene_sherpa_manager_roles_schema
        }
    )

    def prepare_action_data(self, action_data: ActionData) -> ActionData:
        self.gruene_results: dict[int, dict[str, Any]] = {}
        return super().prepare_action_data(action_data)

    def check_permissions(self, instance: dict[str, Any]) -> None:
        gruene_check_manager_permission(self.datastore, self.user_id, instance["id"])

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        committee_id = instance["id"]
        roles = instance.get("gruene_sherpa_manager_roles")
        if roles is None:
            roles = (
                self.datastore.get(
                    fqid_from_collection_and_id("committee", committee_id),
                    ["gruene_sherpa_manager_roles"],
                    lock_result=False,
                ).get("gruene_sherpa_manager_roles")
                or []
            )
        adapter = get_sherpa_adapter()
        # Without roles, nobody needs Sherpa: the sync only removes the admins
        # that it has set.
        if roles:
            if adapter is None:
                raise ActionException("Sherpa is not connected.")
            if "gruene_sherpa_manager_roles" in instance:
                gruene_check_roles(adapter, roles)
        plan = gruene_compute_committee_plan(
            self.datastore, adapter, committee_id, roles
        )

        manager_ids = set(plan.manager_ids)
        managed_ids = set(plan.managed_ids)
        if plan.new_accounts:
            gender_ids = gruene_gender_ids(self.datastore)
            usernames = self.generate_usernames(
                [gruene_username_base(member) for member in plan.new_accounts]
            )
            results = (
                self.execute_other_action(
                    UserCreate,
                    [
                        gruene_account_payload(member, username, gender_ids)
                        for member, username in zip(plan.new_accounts, usernames)
                    ],
                )
                or []
            )
            for result in results:
                if result and (user_id := result.get("id")):
                    manager_ids.add(user_id)
                    managed_ids.add(user_id)
        if plan.fill:
            self.execute_other_action(
                UserUpdate,
                [
                    {"id": user_id, **fill}
                    for user_id, fill in sorted(plan.fill.items())
                ],
            )

        self.gruene_results[committee_id] = plan.counts()
        instance["manager_ids"] = sorted(manager_ids)
        instance["gruene_sherpa_manager_ids"] = sorted(managed_ids)
        instance["gruene_sherpa_synced_at"] = datetime.now(ZoneInfo("UTC"))
        return instance

    def create_action_result_element(
        self, instance: dict[str, Any]
    ) -> ActionResultElement | None:
        return {"id": instance["id"], **self.gruene_results.get(instance["id"], {})}
