"""GRUENE (Weiterentwicklungen II): Redeboxen, in die Redebox gehen."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from ....models.models import GrueneSpeechBoxEntry
from ....permissions.permission_helper import has_perm
from ....permissions.permissions import Permissions
from ....shared.exceptions import ActionException, MissingPermission
from ....shared.patterns import fqid_from_collection_and_id
from ...mixins.create_action_with_inferred_meeting import (
    CreateActionWithInferredMeeting,
)
from ...mixins.delegation_based_restriction_mixin import DelegationBasedRestrictionMixin
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ..speaker.gruene_speech_box import (
    GRUENE_BOX_OPEN,
    GRUENE_BOX_WOMEN,
    gruene_box_entries,
    gruene_is_female,
    gruene_waiting_meeting_user_ids,
)


@register_action("gruene_speech_box_entry.create")
class GrueneSpeechBoxEntryCreate(
    DelegationBasedRestrictionMixin, CreateActionWithInferredMeeting
):
    """
    Action to go into the speech box of a list of speakers. Participants with
    list_of_speakers.can_be_speaker can put themselves in, those with
    list_of_speakers.can_manage everybody. A participant is in at most one box
    of a list of speakers and not while waiting on it with a normal speech.
    """

    model = GrueneSpeechBoxEntry()
    relation_field_for_meeting = "list_of_speakers_id"
    schema = DefaultSchema(GrueneSpeechBoxEntry()).get_create_schema(
        required_properties=["list_of_speakers_id", "meeting_user_id"],
        optional_properties=["box"],
    )

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        instance.setdefault("box", GRUENE_BOX_OPEN)
        instance["created"] = datetime.now(ZoneInfo("UTC"))
        return instance

    def validate_fields(self, instance: dict[str, Any]) -> dict[str, Any]:
        list_of_speakers_id = instance["list_of_speakers_id"]
        meeting_user_id = instance["meeting_user_id"]
        list_of_speakers = self.datastore.get(
            fqid_from_collection_and_id("list_of_speakers", list_of_speakers_id),
            ["meeting_id", "closed"],
        )
        meeting_id = list_of_speakers["meeting_id"]
        meeting = self.datastore.get(
            fqid_from_collection_and_id("meeting", meeting_id),
            [
                "gruene_speech_box_enabled",
                "gruene_speech_box_quoted",
                "list_of_speakers_present_users_only",
                "list_of_speakers_allow_multiple_speakers",
            ],
        )
        if not meeting.get("gruene_speech_box_enabled"):
            raise ActionException("The speech box is not switched on in this meeting.")
        meeting_user = self.datastore.get(
            fqid_from_collection_and_id("meeting_user", meeting_user_id),
            ["user_id", "meeting_id"],
        )
        user_id = meeting_user.get("user_id")
        if instance.get("box") == GRUENE_BOX_WOMEN:
            if not meeting.get("gruene_speech_box_quoted"):
                raise ActionException("This meeting has no speech box for women.")
            if not user_id or not gruene_is_female(self.datastore, user_id):
                raise ActionException(
                    "Only women can go into the speech box for women."
                )
        if list_of_speakers.get("closed") and not has_perm(
            self.datastore,
            self.user_id,
            Permissions.ListOfSpeakers.CAN_MANAGE,
            meeting_id,
        ):
            raise ActionException("The list of speakers is closed.")
        if meeting.get("list_of_speakers_present_users_only") and user_id:
            user = self.datastore.get(
                fqid_from_collection_and_id("user", user_id),
                ["is_present_in_meeting_ids"],
            )
            if meeting_id not in (user.get("is_present_in_meeting_ids") or ()):
                raise ActionException(
                    "Only present users can be on the list of speakers."
                )
        if gruene_box_entries(
            self.datastore, list_of_speakers_id, meeting_user_id, lock_result=True
        ):
            raise ActionException(
                "The participant is already in the speech box of this list of speakers."
            )
        if not meeting.get(
            "list_of_speakers_allow_multiple_speakers"
        ) and meeting_user_id in gruene_waiting_meeting_user_ids(
            self.datastore, list_of_speakers_id
        ):
            raise ActionException("The participant is already on the list of speakers.")
        return super().validate_fields(instance)

    def check_permissions(self, instance: dict[str, Any]) -> None:
        meeting_id = self.get_meeting_id(instance)
        permission = Permissions.ListOfSpeakers.CAN_MANAGE
        meeting_user = self.datastore.get(
            fqid_from_collection_and_id("meeting_user", instance["meeting_user_id"]),
            ["user_id"],
        )
        restricted = self.check_delegator_restriction(
            "users_forbid_delegator_in_list_of_speakers", [meeting_id]
        )
        if meeting_user.get("user_id") == self.user_id and not restricted:
            permission = Permissions.ListOfSpeakers.CAN_BE_SPEAKER
        if has_perm(self.datastore, self.user_id, permission, meeting_id):
            return
        raise MissingPermission(permission)
