"""GRUENE (Wunsch 13): KI-Schnittstelle, KI-Zugang ändern."""

from datetime import datetime, timezone
from time import time
from typing import Any

from ....models.models import GrueneAiAccess
from ....permissions.management_levels import OrganizationManagementLevel
from ....shared.exceptions import ActionException
from ...generics.update import UpdateAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


def gruene_check_expires_at(instance: dict[str, Any]) -> None:
    """
    An expiry date must lie in the future. The payload has Unix seconds, the
    database needs a datetime.
    """
    expires_at = instance.get("expires_at")
    if isinstance(expires_at, int):
        if expires_at <= time():
            raise ActionException("The expiry date must be in the future.")
        instance["expires_at"] = datetime.fromtimestamp(expires_at, tz=timezone.utc)


@register_action("gruene_ai_access.update")
class GrueneAiAccessUpdate(UpdateAction):
    """
    Action to change the name, the rights or the expiry date of an AI access.
    Every superadmin can change every AI access.
    """

    model = GrueneAiAccess()
    schema = DefaultSchema(GrueneAiAccess()).get_update_schema(
        optional_properties=["name", "read_only", "expires_at"],
    )
    permission = OrganizationManagementLevel.SUPERADMIN
    skip_archived_meeting_check = True

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        gruene_check_expires_at(instance)
        return instance
