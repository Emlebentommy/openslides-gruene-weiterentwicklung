"""GRUENE (Wunsch 3, Änderungswunsch Ä7): Sherpa-Import, Plan eines Abgleichs.

Die Aktion meeting.gruene_sherpa_sync führt den Plan aus, der Presenter
gruene_sherpa_preview zeigt ihn vorher an. Beide nutzen diese Berechnung.

Für jede Person gilt:
- gewünscht: alle Gruppen der Berechtigungsgruppen, zu deren Gruppe in
  Sherpa das Mitglied gehört.
- verwaltet (meeting_user/gruene_sherpa_group_ids): die Gruppen, in die der
  Abgleich die Person gebracht hat.
- Neue Gruppen = (jetzige ohne verwaltete, die nicht mehr gewünscht sind)
  plus gewünschte. Von Hand vergebene Gruppen bleiben also immer erhalten.
- Bleibt keine Gruppe übrig, verlässt die Person die Veranstaltung. Konten
  werden nie gelöscht.

Zuordnung von Mitglied und Konto: zuerst user/saml_id = SSO-ID, dann
user/member_number = Mitgliedsnummer oder = SSO-ID. Ohne Konto legt der
Abgleich eins an.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from ....services.database.interface import Database
from ....services.sherpa import SherpaAdapter, SherpaMember
from ....shared.filters import And, FilterOperator, Or
from ....shared.patterns import fqid_from_collection_and_id
from ...mixins.send_email_mixin import EmailUtils
from .checks import gruene_rule_payload

# Sherpa gender key -> name of the gender in OpenSlides. "none" has no gender.
GRUENE_SHERPA_GENDER_NAMES = {
    "female": "female",
    "male": "male",
    "diverse": "diverse",
}

GRUENE_SHERPA_USER_FIELDS = [
    "username",
    "first_name",
    "last_name",
    "email",
    "gender_id",
    "saml_id",
    "member_number",
]

# Fields of an existing account that the sync fills from Sherpa if empty.
GRUENE_SHERPA_FILL_FIELDS = ("first_name", "last_name", "email", "gender_id")


@dataclass
class GrueneSherpaNewAccount:
    member: SherpaMember
    group_ids: list[int]


@dataclass
class GrueneSherpaChange:
    user_id: int
    meeting_user_id: int | None
    name: str
    previous_group_ids: list[int]
    # Groups after the sync. An empty list means: leaves the meeting.
    group_ids: list[int]
    managed_group_ids: list[int]
    managed_changed: bool
    # Empty account fields that Sherpa fills.
    fill: dict[str, Any] = field(default_factory=dict)


@dataclass
class GrueneSherpaPlan:
    members: int = 0
    new_accounts: list[GrueneSherpaNewAccount] = field(default_factory=list)
    # Existing accounts that join the meeting.
    added: list[GrueneSherpaChange] = field(default_factory=list)
    # Participants whose groups change.
    changed: list[GrueneSherpaChange] = field(default_factory=list)
    # Participants that leave the meeting.
    removed: list[GrueneSherpaChange] = field(default_factory=list)
    # Participants whose groups stay the same, but whose marker of managed
    # groups or account fields change.
    updated_silently: list[GrueneSherpaChange] = field(default_factory=list)
    unchanged: int = 0
    # Number of members per permission group, in the order of the permission
    # groups.
    rule_members: list[int] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        return {
            "members": self.members,
            "created": len(self.new_accounts),
            "added": len(self.added),
            "changed": len(self.changed),
            "removed": len(self.removed),
            "unchanged": self.unchanged,
        }


def gruene_vote_running(datastore: Database, meeting_id: int) -> bool:
    return datastore.exists(
        "poll",
        And(
            FilterOperator("meeting_id", "=", meeting_id),
            FilterOperator("state", "=", "started"),
        ),
        lock_result=False,
    )


def gruene_meeting_rules(datastore: Database, meeting_id: int) -> list[dict[str, Any]]:
    # Filter instead of meeting.gruene_sherpa_rule_ids: the generic delete
    # action does not update that reverse relation, so a rule deleted earlier
    # in the same request would still be listed there. filter() takes rules
    # created, changed and deleted in this request into account.
    rules = datastore.filter(
        "gruene_sherpa_rule",
        FilterOperator("meeting_id", "=", meeting_id),
        ["unit", "sherpa_group", "group_ids"],
        lock_result=False,
    )
    return [gruene_rule_payload(rules[rule_id]) for rule_id in sorted(rules)]


def gruene_user_name(user: dict[str, Any]) -> str:
    name = f"{user.get('first_name') or ''} {user.get('last_name') or ''}".strip()
    return name or user.get("username") or ""


def gruene_compute_sync_plan(
    datastore: Database,
    adapter: SherpaAdapter,
    meeting_id: int,
    rules: list[dict[str, Any]],
) -> GrueneSherpaPlan:
    plan = GrueneSherpaPlan()
    meeting = datastore.get(
        fqid_from_collection_and_id("meeting", meeting_id),
        ["group_ids", "admin_group_id", "anonymous_group_id"],
        lock_result=False,
    )
    allowed_group_ids = set(meeting.get("group_ids") or []) - {
        meeting.get("admin_group_id"),
        meeting.get("anonymous_group_id"),
    }

    # Desired groups per member.
    members: dict[str, SherpaMember] = {}
    desired_by_member: dict[str, set[int]] = {}
    for rule in rules:
        group_ids = set(rule.get("group_ids") or []) & allowed_group_ids
        unit, sherpa_group = rule.get("unit"), rule.get("sherpa_group")
        found = (
            adapter.find_group_members(unit, sherpa_group)
            if unit and sherpa_group
            else []
        )
        plan.rule_members.append(len(found))
        if not group_ids:
            continue
        for member in found:
            members[member.member_number] = member
            desired_by_member.setdefault(member.member_number, set()).update(group_ids)
    plan.members = len(members)

    # Accounts of these members.
    users = gruene_find_users(datastore, list(members.values()))
    user_id_by_member = gruene_match_users(users, members.values())
    used_numbers = {
        u["member_number"] for u in users.values() if u.get("member_number")
    }
    gender_ids = gruene_gender_ids(datastore)

    desired_by_user: dict[int, set[int]] = {}
    member_by_user: dict[int, SherpaMember] = {}
    for number, member in sorted(members.items()):
        user_id = user_id_by_member.get(number)
        desired = desired_by_member[number]
        if user_id:
            desired_by_user.setdefault(user_id, set()).update(desired)
            member_by_user.setdefault(user_id, member)
        else:
            plan.new_accounts.append(GrueneSherpaNewAccount(member, sorted(desired)))

    # Participants of the meeting.
    meeting_users = datastore.filter(
        "meeting_user",
        FilterOperator("meeting_id", "=", meeting_id),
        ["id", "user_id", "group_ids", "gruene_sherpa_group_ids"],
        lock_result=False,
    )
    meeting_user_by_user = {
        mu["user_id"]: mu for mu in meeting_users.values() if mu.get("user_id")
    }
    managed_user_ids = {
        user_id
        for user_id, mu in meeting_user_by_user.items()
        if mu.get("gruene_sherpa_group_ids")
    }
    # Names of participants that no permission group matches any more.
    missing_user_ids = list(managed_user_ids - set(users))
    if missing_user_ids:
        users.update(
            datastore.filter(
                "user",
                FilterOperator("id", "in", missing_user_ids),
                GRUENE_SHERPA_USER_FIELDS,
                lock_result=False,
            )
        )

    for user_id in sorted(set(desired_by_user) | managed_user_ids):
        mu = meeting_user_by_user.get(user_id, {})
        current = set(mu.get("group_ids") or [])
        managed = set(mu.get("gruene_sherpa_group_ids") or [])
        desired = desired_by_user.get(user_id, set())
        new_groups = (current - (managed - desired)) | desired
        new_managed = (managed & desired) | (desired - current)
        user = users.get(user_id, {})
        fill = {}
        if matched := member_by_user.get(user_id):
            fill = gruene_fill_fields(user, matched, gender_ids, used_numbers)
        change = GrueneSherpaChange(
            user_id=user_id,
            meeting_user_id=mu.get("id"),
            name=gruene_user_name(user),
            previous_group_ids=sorted(current),
            group_ids=sorted(new_groups),
            managed_group_ids=sorted(new_managed),
            managed_changed=new_managed != managed,
            fill=fill,
        )
        if not current and new_groups:
            plan.added.append(change)
        elif current and not new_groups:
            plan.removed.append(change)
        elif new_groups != current:
            plan.changed.append(change)
        else:
            if change.managed_changed or fill:
                plan.updated_silently.append(change)
            if current:
                plan.unchanged += 1
    return plan


def gruene_find_users(
    datastore: Database, members: list[SherpaMember]
) -> dict[int, dict[str, Any]]:
    if not members:
        return {}
    sso_ids = sorted({m.sso_id for m in members if m.sso_id})
    numbers = sorted({m.member_number for m in members} | set(sso_ids))
    filters = [FilterOperator("member_number", "in", numbers)]
    if sso_ids:
        filters.append(FilterOperator("saml_id", "in", sso_ids))
    return datastore.filter(
        "user", Or(filters), GRUENE_SHERPA_USER_FIELDS, lock_result=False
    )


def gruene_match_users(
    users: dict[int, dict[str, Any]], members: Iterable[SherpaMember]
) -> dict[str, int]:
    """
    Assigns the accounts from gruene_find_users to the members: first
    user/saml_id = SSO-ID, then user/member_number = member number, then
    user/member_number = SSO-ID. Returns the user id per member number, only
    for members with an account.
    """
    by_saml_id = {u["saml_id"]: id_ for id_, u in users.items() if u.get("saml_id")}
    by_number = {
        u["member_number"]: id_ for id_, u in users.items() if u.get("member_number")
    }
    user_ids: dict[str, int] = {}
    for member in members:
        user_id = (
            (member.sso_id and by_saml_id.get(member.sso_id))
            or by_number.get(member.member_number)
            or (member.sso_id and by_number.get(member.sso_id))
        )
        if user_id:
            user_ids[member.member_number] = user_id
    return user_ids


def gruene_gender_ids(datastore: Database) -> dict[str, int]:
    genders = datastore.get_all("gender", ["name"], lock_result=False)
    by_name = {gender.get("name"): id_ for id_, gender in genders.items()}
    return {
        key: by_name[name]
        for key, name in GRUENE_SHERPA_GENDER_NAMES.items()
        if name in by_name
    }


def gruene_member_fields(
    member: SherpaMember, gender_ids: dict[str, int]
) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    if member.first_name:
        fields["first_name"] = member.first_name
    if member.last_name:
        fields["last_name"] = member.last_name
    if member.email and EmailUtils.check_email(member.email):
        fields["email"] = member.email
    if member.gender and member.gender in gender_ids:
        fields["gender_id"] = gender_ids[member.gender]
    return fields


def gruene_fill_fields(
    user: dict[str, Any],
    member: SherpaMember,
    gender_ids: dict[str, int],
    used_numbers: set[str],
) -> dict[str, Any]:
    fill = {
        key: value
        for key, value in gruene_member_fields(member, gender_ids).items()
        if key in GRUENE_SHERPA_FILL_FIELDS and value and not user.get(key)
    }
    if not user.get("member_number") and member.member_number not in used_numbers:
        fill["member_number"] = member.member_number
        used_numbers.add(member.member_number)
    return fill
