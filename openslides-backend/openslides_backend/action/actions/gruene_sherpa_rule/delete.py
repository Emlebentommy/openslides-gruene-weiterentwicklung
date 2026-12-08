"""GRUENE (Wunsch 3, Änderungswunsch Ä7): Sherpa-Import, Berechtigungsgruppe
löschen."""

from ....models.models import GrueneSherpaRule
from ....permissions.permissions import Permissions
from ...generics.delete import DeleteAction
from ...util.default_schema import DefaultSchema
from ...util.register import register_action


@register_action("gruene_sherpa_rule.delete")
class GrueneSherpaRuleDelete(DeleteAction):
    """
    Action to delete a permission group of the Sherpa import. The next
    synchronization removes the participants that only this permission group
    brought into its groups.
    """

    model = GrueneSherpaRule()
    schema = DefaultSchema(GrueneSherpaRule()).get_delete_schema()
    permission = Permissions.User.CAN_MANAGE
