// GRUENE: Redeboxen (Weiterentwicklungen II)
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';
import { MeetingUserFieldsets } from '@app/domain/fieldsets/user';

/**
 * Follow of a list of speakers to the entries of its speech box, with the
 * names for those who may see them.
 */
export const GRUENE_SPEECH_BOX_FOLLOW = {
    idField: `gruene_speech_box_entry_ids`,
    fieldset: FULL_FIELDSET,
    follow: [{ idField: `meeting_user_id`, ...MeetingUserFieldsets.FullNameSubscription }]
};
