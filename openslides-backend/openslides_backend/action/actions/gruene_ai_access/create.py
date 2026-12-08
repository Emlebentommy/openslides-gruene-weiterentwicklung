"""GRUENE (Wunsch 13): KI-Schnittstelle, KI-Zugang anlegen."""

from datetime import datetime, timezone
from typing import Any

from ....models.models import GrueneAiAccess
from ....permissions.management_levels import OrganizationManagementLevel
from ....shared.exceptions import ActionException
from ....shared.filters import FilterOperator
from ....shared.util import ONE_ORGANIZATION_ID
from ...generics.create import CreateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .update import gruene_check_expires_at

# The client sends the SHA-256 hash of the key, never the key itself.
GRUENE_TOKEN_HASH_SCHEMA = {
    "type": "string",
    "pattern": "^[0-9a-f]{64}$",
    "description": "Hex encoded SHA-256 hash of the secret key.",
}
GRUENE_TOKEN_HINT_SCHEMA = {
    "type": "string",
    "pattern": "^[A-Za-z0-9_-]{1,8}$",
    "description": "The last characters of the key.",
}


@register_action("gruene_ai_access.create")
class GrueneAiAccessCreate(CreateAction):
    """
    Action to create an AI access for the request user. The client creates
    the secret key and only sends its SHA-256 hash, so the key appears
    neither in the database nor in action results or logs.
    """

    model = GrueneAiAccess()
    schema = DefaultSchema(GrueneAiAccess()).get_create_schema(
        required_properties=["name"],
        optional_properties=["read_only", "expires_at"],
        additional_required_fields={"token_hash": GRUENE_TOKEN_HASH_SCHEMA},
        additional_optional_fields={"token_hint": GRUENE_TOKEN_HINT_SCHEMA},
    )
    permission = OrganizationManagementLevel.SUPERADMIN
    skip_archived_meeting_check = True

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        if self.datastore.exists(
            "gruene_ai_access",
            FilterOperator("token_hash", "=", instance["token_hash"]),
            lock_result=False,
        ):
            raise ActionException("This key already exists. Please create a new one.")
        gruene_check_expires_at(instance)
        instance["user_id"] = self.user_id
        instance["created_at"] = datetime.now(timezone.utc)
        instance["organization_id"] = ONE_ORGANIZATION_ID
        return instance
