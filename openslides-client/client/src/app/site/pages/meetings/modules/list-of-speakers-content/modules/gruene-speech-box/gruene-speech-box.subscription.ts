// GRUENE: Redeboxen (Weiterentwicklungen II)
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';
import { MeetingUserFieldsets, UserFieldsets } from '@app/domain/fieldsets/user';

/**
 * Follow of a list of speakers to the entries of its speech box, with the
 * names for those who may see them. Ä1: with the presence, so that those who
 * manage the list see who is skipped in the draw.
 */
export const GRUENE_SPEECH_BOX_FOLLOW = {
    idField: `gruene_speech_box_entry_ids`,
    fieldset: FULL_FIELDSET,
    follow: [
        {
            idField: `meeting_user_id`,
            ...MeetingUserFieldsets.FullNameSubscription,
            follow: [
                {
                    idField: `user_id`,
                    ...UserFieldsets.FullNameSubscription,
                    additionalFields: [`is_present_in_meeting_ids`]
                },
                { idField: `structure_level_ids`, fieldset: [`name`] }
            ]
        }
    ]
};
