"""GRUENE (Wunsch 3): Teilnehmende über Sherpa-Regeln, Kennzeichen der
Gruppen, in die der Abgleich eine Person gebracht hat."""

from ....models.models import MeetingUser
from ...generics.update import UpdateAction
from ...util.action_type import ActionType
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action(
    "meeting_user.gruene_set_sherpa_groups", action_type=ActionType.BACKEND_INTERNAL
)
class MeetingUserGrueneSetSherpaGroups(UpdateAction):
    """
    Internal action of meeting.gruene_sherpa_sync: stores which groups of a
    participant the synchronization manages.
    """

    model = MeetingUser()
    schema = DefaultSchema(MeetingUser()).get_update_schema(
        required_properties=["gruene_sherpa_group_ids"]
    )
