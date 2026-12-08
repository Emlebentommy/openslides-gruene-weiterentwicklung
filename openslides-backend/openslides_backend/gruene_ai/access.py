"""
GRUENE (Wunsch 13): KI-Schnittstelle. Prüft den Schlüssel einer Anfrage.

Der Browser erzeugt den Schlüssel (osmcp_…), OpenSlides kennt nur seinen
SHA-256-Hash (gruene_ai_access/token_hash). Bei jeder Anfrage gilt: Der
Schlüssel gehört zu einem KI-Zugang, der nicht abgelaufen ist, die
KI-Schnittstelle ist eingeschaltet und die Person ist aktiv und Superadmin.
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from ..action.action_handler import ActionHandler
from ..permissions.management_levels import OrganizationManagementLevel
from ..services.database.interface import Database
from ..shared.filters import FilterOperator
from ..shared.interfaces.env import Env
from ..shared.interfaces.logging import LoggingModule
from ..shared.interfaces.services import Services
from ..shared.patterns import fqid_from_collection_and_id
from ..shared.util import ONE_ORGANIZATION_FQID

GRUENE_AI_TOKEN_PREFIX = "osmcp_"
GRUENE_AI_TOKEN_MAX_LENGTH = 200
# last_used_at is written at most this often (seconds).
GRUENE_AI_TOUCH_INTERVAL = 300


class GrueneAiAccessError(Exception):
    """The request is not allowed. status is the HTTP status code."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass
class GrueneAiAccess:
    id: int
    name: str
    read_only: bool
    user_id: int
    user_name: str
    needs_touch: bool


def gruene_ai_token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def gruene_ai_authenticate(
    datastore: Database, authorization: str | None
) -> GrueneAiAccess:
    """
    Returns the AI access for the Authorization header of a request or raises
    GrueneAiAccessError.
    """
    token = ""
    if authorization and authorization[:7].lower() == "bearer ":
        token = authorization[7:].strip()
    if not token:
        raise GrueneAiAccessError(
            401, "Missing key. Send it as 'Authorization: Bearer osmcp_…'."
        )
    if (
        not token.startswith(GRUENE_AI_TOKEN_PREFIX)
        or len(token) > GRUENE_AI_TOKEN_MAX_LENGTH
    ):
        raise GrueneAiAccessError(401, "Invalid key.")

    accesses = datastore.filter(
        "gruene_ai_access",
        FilterOperator("token_hash", "=", gruene_ai_token_hash(token)),
        ["id", "name", "read_only", "user_id", "expires_at", "last_used_at"],
        lock_result=False,
    )
    if len(accesses) != 1:
        raise GrueneAiAccessError(401, "Unknown or revoked key.")
    access = next(iter(accesses.values()))
    now = datetime.now(timezone.utc)
    if (expires_at := as_datetime(access.get("expires_at"))) and expires_at <= now:
        raise GrueneAiAccessError(401, "The key has expired.")

    organization = datastore.get(
        ONE_ORGANIZATION_FQID, ["gruene_ai_enabled"], lock_result=False
    )
    if not organization.get("gruene_ai_enabled"):
        raise GrueneAiAccessError(
            403, "The AI interface of this OpenSlides is switched off."
        )

    user = datastore.get(
        fqid_from_collection_and_id("user", access["user_id"]),
        [
            "is_active",
            "organization_management_level",
            "username",
            "first_name",
            "last_name",
        ],
        lock_result=False,
        raise_exception=False,
    )
    if (
        not user
        or not user.get("is_active")
        or user.get("organization_management_level")
        != OrganizationManagementLevel.SUPERADMIN
    ):
        raise GrueneAiAccessError(
            403,
            "Only active superadmins can use the AI interface. The person of this key is not.",
        )

    last_used_at = as_datetime(access.get("last_used_at"))
    return GrueneAiAccess(
        id=access["id"],
        name=access.get("name", ""),
        read_only=bool(access.get("read_only")),
        user_id=access["user_id"],
        user_name=" ".join(
            part for part in (user.get("first_name"), user.get("last_name")) if part
        )
        or user.get("username", ""),
        needs_touch=last_used_at is None
        or (now - last_used_at).total_seconds() >= GRUENE_AI_TOUCH_INTERVAL,
    )


def gruene_ai_touch(
    env: Env, services: Services, logging: LoggingModule, access: GrueneAiAccess
) -> None:
    """Sets last_used_at. A failure must not stop the request."""
    if not access.needs_touch:
        return
    try:
        ActionHandler(env, services, logging).execute_internal_action(
            "gruene_ai_access.touch", {"id": access.id}
        )
    except Exception as exception:
        logging.getLogger(__name__).warning(
            f"GRUENE KI-Zugang {access.id}: last_used_at not set: {exception}"
        )


def as_datetime(value: Any) -> datetime | None:
    """The database returns datetime, tests may store Unix timestamps."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromtimestamp(int(value), timezone.utc)
