"""
GRUENE (Fehlerbehebung Redelisten-Countdown): interne Aktion, mit der die
Redeliste ihren Countdown einschließlich gruene_normal_default_time setzt.
Siehe speaker/gruene_los_countdown.py. Für Clients nicht aufrufbar.
"""

from ....models.models import ProjectorCountdown
from ...generics.update import UpdateAction
from ...util.action_type import ActionType
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action(
    "projector_countdown.gruene_update", action_type=ActionType.BACKEND_INTERNAL
)
class ProjectorCountdownGrueneUpdate(UpdateAction):
    """
    Internal action to set the list of speakers countdown, including the
    saved normal speaking time.
    """

    model = ProjectorCountdown()
    schema = DefaultSchema(ProjectorCountdown()).get_update_schema(
        required_properties=[],
        optional_properties=[
            "default_time",
            "countdown_time",
            "running",
            "gruene_normal_default_time",
        ],
    )
