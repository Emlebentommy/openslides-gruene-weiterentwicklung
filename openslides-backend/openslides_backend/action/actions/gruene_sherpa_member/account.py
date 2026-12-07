"""GRUENE (Wunsch 4): Konto zu einem GrünesNetz-Namen.

Der Assistent „Neue*r Teilnehmer*in“ ruft die Aktion auf, wenn die
Teilnehmendenverwaltung eine Person auswählt, die sie über den
GrünesNetz-Namen in der Sherpa gefunden hat. Die Aktion gibt das Konto der
Person zurück und legt es an, wenn es fehlt. Bei einem bestehenden Konto
füllt sie wie der Sherpa-Abgleich nur leere Felder.

Neue Konten bekommen die SSO-ID. So meldet sich die Person später mit ihrem
GrünesNetz-Zugang bei genau diesem Konto an, statt dass ein zweites entsteht.
user.create erlaubt die SSO-ID sonst nur mit dem Organisationsrecht
can_manage_users, deshalb legt diese Aktion das Konto intern an. Die übrigen
Daten kommen ebenfalls aus der Sherpa, nicht aus dem Request.

In die Veranstaltung kommt die Person erst mit dem letzten Schritt des
Assistenten (user.update mit Gruppen usw.).
"""

from collections.abc import Iterable
from typing import Any

from ....models.models import User
from ....permissions.permissions import Permissions
from ....shared.exceptions import ActionException
from ....shared.interfaces.event import Event
from ....shared.schema import required_id_schema
from ...action import Action
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ...util.typing import ActionData, ActionResultElement
from ..gruene_sherpa_rule.conditions import gruene_require_sherpa
from ..gruene_sherpa_rule.plan import gruene_fill_fields, gruene_gender_ids
from ..gruene_sherpa_rule.sync import gruene_account_payload, gruene_username_base
from ..user.create import UserCreate
from ..user.update import UserUpdate
from ..user.user_mixins import UsernameMixin
from .lookup import (
    GRUENE_ACCOUNT_RESULT_FIELDS,
    gruene_find_member_account,
    gruene_netz_name_schema,
)


@register_action("user.gruene_sherpa_account")
class UserGrueneSherpaAccount(UsernameMixin, Action):
    """
    Action to get or create the account of the Sherpa member with the given
    GrünesNetz name. Does not add the account to the meeting.
    """

    model = User()
    schema = DefaultSchema(User()).get_default_schema(
        additional_required_fields={
            "meeting_id": required_id_schema,
            "gruenes_netz_name": gruene_netz_name_schema,
        },
        title="Account of a Sherpa member",
        description="Gets or creates the account of the member with this GrünesNetz name.",
    )
    permission = Permissions.User.CAN_MANAGE

    def prepare_action_data(self, action_data: ActionData) -> ActionData:
        self.gruene_results: dict[int, dict[str, Any]] = {}
        return super().prepare_action_data(action_data)

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        adapter = gruene_require_sherpa()
        name = instance["gruenes_netz_name"].strip()
        found = gruene_find_member_account(self.datastore, adapter, name)
        if found is None:
            raise ActionException(
                "There is no member with the GrünesNetz name {{name}}.",
                message_args={"name": name},
            )
        member = found.member
        gender_ids = gruene_gender_ids(self.datastore)
        if found.user_id:
            user_id = found.user_id
            fill = gruene_fill_fields(
                found.user, member, gender_ids, found.used_numbers
            )
            if fill:
                self.execute_other_action(UserUpdate, [{"id": user_id, **fill}])
            account = {**found.user, **fill}
            created = False
        else:
            username = self.generate_usernames([gruene_username_base(member)])[0]
            account = gruene_account_payload(member, username, gender_ids)
            results = self.execute_other_action(UserCreate, [account]) or []
            if not results or not results[0]:
                raise ActionException("The account could not be created.")
            user_id = results[0]["id"]
            created = True
        self.gruene_results[user_id] = {
            "id": user_id,
            "created": created,
            **{key: account.get(key) for key in GRUENE_ACCOUNT_RESULT_FIELDS},
        }
        # The action itself writes nothing; the nested actions did.
        return {"id": user_id}

    def create_events(self, instance: dict[str, Any]) -> Iterable[Event]:
        return []

    def create_action_result_element(
        self, instance: dict[str, Any]
    ) -> ActionResultElement | None:
        return self.gruene_results[instance["id"]]
