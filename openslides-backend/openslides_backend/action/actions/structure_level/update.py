from openslides_backend.action.generics.update import UpdateAction

from ....models.models import StructureLevel
from ....permissions.permissions import Permissions
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("structure_level.update")
class StructureLevelUpdateAction(UpdateAction):
    model = StructureLevel()
    # GRUENE: gruene_delegate_seats, Kontingent der Stimmkarte (Wunsch 8)
    schema = DefaultSchema(StructureLevel()).get_update_schema(
        optional_properties=["name", "color", "default_time", "gruene_delegate_seats"],
    )
    permission = Permissions.User.CAN_MANAGE
