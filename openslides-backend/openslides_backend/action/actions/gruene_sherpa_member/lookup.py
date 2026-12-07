"""GRUENE (Wunsch 4): Teilnehmende über den GrünesNetz-Namen hinzufügen.

Im Assistenten „Neue*r Teilnehmer*in“ reicht statt der persönlichen Daten der
GrünesNetz-Name. Die Sherpa liefert dazu SSO-ID, Mitgliedsnummer, Name,
E-Mail und Geschlecht. Das Konto der Person wird wie beim Sherpa-Abgleich
gefunden: über die SSO-ID, sonst über die Mitgliedsnummer (auch wenn dort die
SSO-ID steht).

Gesucht wird nur mit dem vollständigen Namen (ohne Groß- und
Kleinschreibung), nie mit einem Teil davon. So lässt sich die Sherpa darüber
nicht durchsuchen.
"""

from dataclasses import dataclass, field
from typing import Any

from ....services.database.interface import Database
from ....services.sherpa import SherpaAdapter, SherpaMember
from ..gruene_sherpa_rule.plan import gruene_find_users, gruene_match_users

GRUENE_NETZ_NAME_MAX_LENGTH = 256

gruene_netz_name_schema = {
    "type": "string",
    "minLength": 1,
    "maxLength": GRUENE_NETZ_NAME_MAX_LENGTH,
}

# The account fields that the client gets back, e.g. to fill the wizard.
GRUENE_ACCOUNT_RESULT_FIELDS = (
    "username",
    "first_name",
    "last_name",
    "email",
    "member_number",
)


@dataclass
class GrueneMemberAccount:
    member: SherpaMember
    # The account of the member, if there is one.
    user_id: int | None = None
    user: dict[str, Any] = field(default_factory=dict)
    # Member numbers of the other accounts found. The member number of the
    # member is only filled in if no other account has it.
    used_numbers: set[str] = field(default_factory=set)


def gruene_find_member_account(
    datastore: Database, adapter: SherpaAdapter, name: str
) -> GrueneMemberAccount | None:
    """
    Returns the member with this GrünesNetz name and its account, or None if
    there is no such member.
    """
    member = adapter.get_member_by_gruenes_netz_name(name)
    if member is None:
        return None
    users = gruene_find_users(datastore, [member])
    user_id = gruene_match_users(users, [member]).get(member.member_number)
    return GrueneMemberAccount(
        member=member,
        user_id=user_id,
        user=users[user_id] if user_id else {},
        used_numbers={
            user["member_number"]
            for id_, user in users.items()
            if id_ != user_id and user.get("member_number")
        },
    )
