"""GRUENE (Wunsch 5): Eigene Seiten, Reihenfolge im Menü."""

from ....models.models import GrueneCustomPage
from ....permissions.permissions import Permissions
from ....shared.filters import FilterOperator
from ...generics.update import UpdateAction
from ...mixins.linear_sort_mixin import LinearSortMixin
from ...mixins.singular_action_mixin import SingularActionMixin
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ...util.typing import ActionData


@register_action("gruene_custom_page.sort")
class GrueneCustomPageSort(LinearSortMixin, SingularActionMixin, UpdateAction):
    """
    Action to sort the custom pages of a meeting.
    """

    model = GrueneCustomPage()
    schema = DefaultSchema(GrueneCustomPage()).get_linear_sort_schema(
        "gruene_custom_page_ids",
        "meeting_id",
    )
    permission = Permissions.GrueneCustomPage.CAN_MANAGE

    def get_updated_instances(self, action_data: ActionData) -> ActionData:
        action_data = super().get_updated_instances(action_data)
        # Action data is an iterable with exactly one item
        instance = next(iter(action_data))
        yield from self.sort_linear(
            instance["gruene_custom_page_ids"],
            FilterOperator("meeting_id", "=", instance["meeting_id"]),
        )
