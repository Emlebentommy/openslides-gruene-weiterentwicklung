"""
GRUENE (Wunsch 13): KI-Schnittstelle, interne Aktion für „zuletzt verwendet“.
Der MCP-Endpunkt (openslides_backend/gruene_ai/access.py) ruft sie intern auf.
Für Clients nicht aufrufbar.
"""

from datetime import datetime, timezone
from typing import Any

from ....models.models import GrueneAiAccess
from ...generics.update import UpdateAction
from ...util.action_type import ActionType
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("gruene_ai_access.touch", action_type=ActionType.STACK_INTERNAL)
class GrueneAiAccessTouch(UpdateAction):
    """
    Internal action to set last_used_at of an AI access to now.
    """

    model = GrueneAiAccess()
    schema = DefaultSchema(GrueneAiAccess()).get_update_schema()
    skip_archived_meeting_check = True

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        instance["last_used_at"] = datetime.now(timezone.utc)
        return instance
