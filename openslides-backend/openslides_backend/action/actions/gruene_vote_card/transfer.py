"""GRUENE (Wunsch 8): Stimmkarte übertragen und zurückholen.

Delegierte übertragen ihre Stimmkarte selbst an eine ersatzdelegierte Person
ihrer Gliederung und holen sie selbst zurück. Die Teilnehmendenverwaltung
(user.can_manage) kann das für alle Delegierten tun; dabei gelten dieselben
Regeln (logic.py). Ohne diese Regeln setzt sie die Stimmrechtsübertragung wie
bisher im Formular der Person.

Beide Aktionen schreiben nur meeting_user/vote_delegated_to_id, über
meeting_user.set_data wie user.update. Damit prüft OpenSlides die Übertragung
wie sonst auch und schreibt die Historie.
"""

from collections.abc import Iterable
from typing import Any

from ....models.models import MeetingUser
from ....permissions.permission_helper import has_perm
from ....permissions.permissions import Permissions
from ....shared.exceptions import ActionException, MissingPermission
from ....shared.interfaces.event import Event
from ....shared.patterns import fqid_from_collection_and_id
from ....shared.schema import required_id_schema
from ...action import Action
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ..meeting_user.set_data import MeetingUserSetData
from .logic import (
    GRUENE_VOTE_CARD_MESSAGES,
    gruene_revoke_problem,
    gruene_transfer_problem,
    gruene_vote_card_context,
)


class GrueneVoteCardAction(Action):
    """The delegate themself or the participant management."""

    model = MeetingUser()

    def check_permissions(self, instance: dict[str, Any]) -> None:
        meeting_user = self.datastore.get(
            fqid_from_collection_and_id("meeting_user", instance["id"]),
            ["meeting_id", "user_id"],
            lock_result=False,
        )
        if self.user_id and meeting_user.get("user_id") == self.user_id:
            return
        if not has_perm(
            self.datastore,
            self.user_id,
            Permissions.User.CAN_MANAGE,
            meeting_user["meeting_id"],
        ):
            raise MissingPermission(Permissions.User.CAN_MANAGE)

    def gruene_set_delegation(
        self, instance: dict[str, Any], vote_delegated_to_id: int | None
    ) -> None:
        self.execute_other_action(
            MeetingUserSetData,
            [{"id": instance["id"], "vote_delegated_to_id": vote_delegated_to_id}],
        )

    def gruene_raise(self, problem: str) -> None:
        raise ActionException(GRUENE_VOTE_CARD_MESSAGES[problem])

    def create_events(self, instance: dict[str, Any]) -> Iterable[Event]:
        # meeting_user.set_data wrote the change.
        return []


@register_action("meeting_user.gruene_vote_card_transfer")
class MeetingUserGrueneVoteCardTransfer(GrueneVoteCardAction):
    """Transfers the vote card of a delegate to a substitute delegate."""

    schema = DefaultSchema(MeetingUser()).get_update_schema(
        additional_required_fields={"substitute_id": required_id_schema},
    )

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        context = gruene_vote_card_context(
            self.datastore, self.get_meeting_id(instance)
        )
        if problem := gruene_transfer_problem(
            context, instance["id"], instance["substitute_id"]
        ):
            self.gruene_raise(problem)
        self.gruene_set_delegation(instance, instance["substitute_id"])
        return instance


@register_action("meeting_user.gruene_vote_card_revoke")
class MeetingUserGrueneVoteCardRevoke(GrueneVoteCardAction):
    """The delegate takes their vote card back."""

    schema = DefaultSchema(MeetingUser()).get_update_schema()

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        context = gruene_vote_card_context(
            self.datastore, self.get_meeting_id(instance)
        )
        if problem := gruene_revoke_problem(context, instance["id"]):
            self.gruene_raise(problem)
        self.gruene_set_delegation(instance, None)
        return instance
