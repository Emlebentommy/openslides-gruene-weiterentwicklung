from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Weiterentwicklungen II, Redeboxen): Introduces the collection
    gruene_speech_box_entry with its relations
    list_of_speakers/gruene_speech_box_entry_ids,
    meeting_user/gruene_speech_box_entry_ids and
    meeting/gruene_speech_box_entry_ids, the settings
    meeting/gruene_speech_box_enabled and meeting/gruene_speech_box_quoted,
    and list_of_speakers/gruene_speech_box_women_next (which box of quoted
    speech boxes the next draw begins with). Existing meetings have no entries
    and the speech box switched off.
    """

    ORIGIN_COLLECTIONS = ["meeting", "list_of_speakers", "meeting_user"]
