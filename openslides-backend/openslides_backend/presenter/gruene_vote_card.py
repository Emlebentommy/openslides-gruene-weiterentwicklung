"""GRUENE (Wunsch 8): Stimmkarte, Daten für die Seite „Stimmkarte“.

Delegierte und Ersatzdelegierte sehen ihre Gliederung: wer delegiert und wer
ersatzdelegiert ist, Anwesenheit, Geschlecht und wer welche Stimmkarte hält.
Alle Gliederungen sieht, wer Teilnehmende verwalten darf (user.can_manage),
und wer Teilnehmende sehen darf (user.can_see), ohne selbst eine Rolle der
Stimmkarte zu haben. Delegierte und Ersatzdelegierte sehen auch mit
user.can_see nur ihre eigene Gliederung: Gewünscht ist eine Übersicht der
eigenen Gliederung, und in großen Veranstaltungen ginge sie zwischen den
anderen unter. (user.can_edit_own_delegation schließt user.can_see ein.)
Für Delegierte, für die die aufrufende Person handeln darf (sie selbst, mit
user.can_manage alle), sagt der Presenter, an wen sie die Stimmkarte
übertragen können und was dagegen spricht. Die Regeln stehen in
action/actions/gruene_vote_card/logic.py.

Ein Presenter, weil Delegierte ohne user.can_see die anderen Personen ihrer
Gliederung über den Autoupdate-Dienst nicht bekommen. Die Seite fragt ihn
regelmäßig ab.
"""

from collections.abc import Callable
from typing import Any

import fastjsonschema

from ..action.actions.gruene_vote_card.logic import (
    ROLE_DELEGATE,
    ROLE_SUBSTITUTE,
    GrueneVoteCardContext,
    GrueneVoteCardPerson,
    gruene_delegate_problem,
    gruene_required_female,
    gruene_revoke_problem,
    gruene_transfer_problem,
    gruene_vote_card_context,
)
from ..action.mixins.meeting_user_helper import get_meeting_user
from ..permissions.permission_helper import has_perm
from ..permissions.permissions import Permissions
from ..shared.exceptions import PermissionDenied
from ..shared.patterns import fqid_from_collection_and_id
from ..shared.schema import required_id_schema, schema_version
from .base import BasePresenter
from .presenter import register_presenter

gruene_vote_card_schema = fastjsonschema.compile(
    {
        "$schema": schema_version,
        "type": "object",
        "title": "gruene_vote_card",
        "description": "The vote cards of the structure levels the operator may see.",
        "properties": {"meeting_id": required_id_schema},
        "required": ["meeting_id"],
        "additionalProperties": False,
    }
)

ROLE_ORDER = {ROLE_DELEGATE: 0, ROLE_SUBSTITUTE: 1}


def sort_key(person: GrueneVoteCardPerson) -> tuple[int, str]:
    return ROLE_ORDER.get(person.role or "", 2), person.name.casefold()


@register_presenter("gruene_vote_card")
class GrueneVoteCard(BasePresenter):
    """
    Returns {"enabled": false, "can_manage": ...} if the vote card is off.
    Otherwise the settings that matter for the page, the visible structure
    levels with their members and the delegates and substitutes without a
    structure level.
    """

    schema = gruene_vote_card_schema

    def get_result(self) -> Any:
        meeting_id = self.data["meeting_id"]
        self.datastore.get(
            fqid_from_collection_and_id("meeting", meeting_id),
            ["id"],
            lock_result=False,
        )
        can_manage = has_perm(
            self.datastore, self.user_id, Permissions.User.CAN_MANAGE, meeting_id
        )
        can_see = can_manage or has_perm(
            self.datastore, self.user_id, Permissions.User.CAN_SEE, meeting_id
        )
        own = (
            get_meeting_user(
                self.datastore, meeting_id, self.user_id, ["id", "group_ids"]
            )
            if self.user_id
            else None
        )
        if not can_see and not (own and own.get("group_ids")):
            raise PermissionDenied(
                "You are not allowed to perform presenter gruene_vote_card. "
                "You are not a participant of this meeting."
            )
        context = gruene_vote_card_context(
            self.datastore, meeting_id, lock_result=False
        )
        if not context.enabled:
            return {"enabled": False, "can_manage": can_manage}

        own_person = context.persons.get(own["id"]) if own else None
        if own_person and not own_person.role:
            own_person = None
        can_see_all = can_manage or (can_see and own_person is None)
        own_level_ids = set(own_person.structure_level_ids) if own_person else set()
        if can_see_all:
            level_ids = [
                level_id
                for level_id, level in context.structure_levels.items()
                if context.members_of_level(level_id)
                or level.get("gruene_delegate_seats")
            ]
            unassigned = [
                person
                for person in context.role_members()
                if not person.structure_level_ids
            ]
        elif own_person:
            level_ids = [
                level_id
                for level_id in own_person.structure_level_ids
                if level_id in context.structure_levels
            ]
            unassigned = [] if own_person.structure_level_ids else [own_person]
        else:
            level_ids, unassigned = [], []

        def may_act(person: GrueneVoteCardPerson) -> bool:
            return person.role == ROLE_DELEGATE and (can_manage or person is own_person)

        levels = [self.level(context, level_id, may_act) for level_id in level_ids]
        return {
            "enabled": True,
            "can_manage": can_manage,
            "can_see_all": can_see_all,
            "gender_quota": context.gender_quota,
            "delegations_enabled": context.delegations_enabled,
            "forbid_delegator_to_vote": context.forbid_delegator_to_vote,
            "groups_configured": context.groups_configured,
            "poll_running": context.poll_running,
            "own_meeting_user_id": own_person.meeting_user_id if own_person else None,
            "own_role": own_person.role if own_person else None,
            # The own structure levels first, then by name.
            "structure_levels": sorted(
                levels,
                key=lambda level: (
                    level["id"] not in own_level_ids,
                    str(level["name"]).casefold(),
                ),
            ),
            "without_structure_level": [
                self.member(context, person, None, may_act(person))
                for person in sorted(unassigned, key=sort_key)
            ],
        }

    def level(
        self,
        context: GrueneVoteCardContext,
        level_id: int,
        may_act: Callable[[GrueneVoteCardPerson], bool],
    ) -> dict[str, Any]:
        level = context.structure_levels[level_id]
        vote_cards = len(context.delegates_of_level(level_id))
        return {
            "id": level_id,
            "name": level.get("name") or "",
            "color": level.get("color"),
            "seats": level.get("gruene_delegate_seats"),
            "vote_cards": vote_cards,
            "female_holders": context.female_holders(level_id),
            "required_female": gruene_required_female(vote_cards),
            "members": [
                self.member(context, person, level_id, may_act(person))
                for person in sorted(context.members_of_level(level_id), key=sort_key)
            ],
        }

    def member(
        self,
        context: GrueneVoteCardContext,
        person: GrueneVoteCardPerson,
        level_id: int | None,
        can_act: bool,
    ) -> dict[str, Any]:
        def ref(meeting_user_id: int) -> dict[str, Any]:
            other = context.persons.get(meeting_user_id)
            return {
                "meeting_user_id": meeting_user_id,
                "name": other.name if other else "",
            }

        data: dict[str, Any] = {
            "meeting_user_id": person.meeting_user_id,
            "user_id": person.user_id,
            "name": person.name,
            "role": person.role,
            "gender": person.gender,
            "female": person.female,
            "present": person.present,
            "several_structure_levels": len(person.structure_level_ids) > 1,
            "vote_delegated_to": (
                ref(person.vote_delegated_to_id)
                if person.vote_delegated_to_id
                else None
            ),
            "vote_delegations_from": [
                ref(meeting_user_id)
                for meeting_user_id in person.vote_delegations_from_ids
            ],
            "can_act": can_act,
        }
        if not can_act:
            return data
        if person.vote_delegated_to_id:
            data["revoke_problem"] = gruene_revoke_problem(
                context, person.meeting_user_id
            )
            return data
        problem = gruene_delegate_problem(context, person.meeting_user_id)
        data["transfer_problem"] = problem
        if problem is None and level_id is not None:
            data["transfer_targets"] = [
                {
                    "meeting_user_id": substitute.meeting_user_id,
                    "problem": gruene_transfer_problem(
                        context, person.meeting_user_id, substitute.meeting_user_id
                    ),
                }
                for substitute in sorted(
                    context.members_of_level(level_id), key=sort_key
                )
                if substitute.role == ROLE_SUBSTITUTE
            ]
        return data
