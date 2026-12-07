"""GRUENE (Wunsch 4): Teilnehmende über den GrünesNetz-Namen hinzufügen, Suche.

gruene_sherpa_member sucht in der Sherpa das Mitglied mit einem
GrünesNetz-Namen und dessen Konto, ohne etwas zu ändern. Der Assistent
„Neue*r Teilnehmer*in“ zeigt das Ergebnis, bevor die Person ausgewählt wird.
Ohne Namen sagt der Presenter nur, ob Sherpa angebunden ist; nur dann zeigt der
Assistent die Sektion „GrünesNetz“.

Braucht das Recht user.can_manage in der Veranstaltung.
"""

from typing import Any

import fastjsonschema

from ..action.actions.gruene_sherpa_member.lookup import (
    GRUENE_ACCOUNT_RESULT_FIELDS,
    GRUENE_NETZ_NAME_MAX_LENGTH,
    gruene_find_member_account,
)
from ..action.mixins.meeting_user_helper import get_meeting_user
from ..services.sherpa import get_sherpa_adapter
from ..shared.schema import required_id_schema, schema_version
from .gruene_sherpa import GrueneSherpaPresenterMixin
from .presenter import register_presenter

gruene_sherpa_member_schema = fastjsonschema.compile(
    {
        "$schema": schema_version,
        "type": "object",
        "title": "gruene_sherpa_member",
        "description": "The Sherpa member with a GrünesNetz name and its account.",
        "properties": {
            "meeting_id": required_id_schema,
            "gruenes_netz_name": {
                "type": "string",
                "maxLength": GRUENE_NETZ_NAME_MAX_LENGTH,
            },
        },
        "required": ["meeting_id"],
        "additionalProperties": False,
    }
)


@register_presenter("gruene_sherpa_member")
class GrueneSherpaMember(GrueneSherpaPresenterMixin):
    """
    Returns {"available": false} if Sherpa is off. Otherwise, for a
    GrünesNetz name, "found" and the member's data, and "user" if the member
    already has an account (with "in_meeting" if the account belongs to a
    group of the meeting).
    """

    schema = gruene_sherpa_member_schema
    gruene_name = "gruene_sherpa_member"

    def get_result(self) -> Any:
        meeting_id = self.data["meeting_id"]
        self.gruene_check_permission(meeting_id)
        adapter = get_sherpa_adapter()
        if adapter is None:
            return {"available": False}
        name = (self.data.get("gruenes_netz_name") or "").strip()
        if not name:
            return {"available": True}
        found = gruene_find_member_account(self.datastore, adapter, name)
        if found is None:
            return {"available": True, "found": False}
        member = found.member
        result: dict[str, Any] = {
            "available": True,
            "found": True,
            "member": {
                "gruenes_netz_name": member.gruenes_netz_name,
                "first_name": member.first_name,
                "last_name": member.last_name,
                "email": member.email,
                "member_number": member.member_number,
            },
        }
        if found.user_id:
            meeting_user = get_meeting_user(
                self.datastore, meeting_id, found.user_id, ["group_ids"]
            )
            result["user"] = {
                "id": found.user_id,
                **{key: found.user.get(key) for key in GRUENE_ACCOUNT_RESULT_FIELDS},
                "in_meeting": bool(meeting_user and meeting_user.get("group_ids")),
            }
        return result
