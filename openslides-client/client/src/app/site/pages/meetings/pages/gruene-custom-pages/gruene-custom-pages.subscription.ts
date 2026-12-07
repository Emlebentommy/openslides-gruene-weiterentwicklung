// GRUENE: Eigene Seiten (Wunsch 5)
import { Id } from '@app/domain/definitions/key-types';
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';
import { SubscriptionConfigGenerator } from '@app/domain/interfaces/subscription-config';

import { ViewMeeting } from '../../view-models/view-meeting';

export const GRUENE_CUSTOM_PAGES_SUBSCRIPTION = `gruene_custom_pages`;

/**
 * All pages of a meeting that the operator can see, with their blocks and
 * files. The menu needs less and gets it from the active meeting
 * subscription.
 */
export const getGrueneCustomPagesSubscriptionConfig: SubscriptionConfigGenerator = (id: Id) => ({
    modelRequest: {
        viewModelCtor: ViewMeeting,
        ids: [id],
        follow: [
            {
                idField: `gruene_custom_page_ids`,
                fieldset: FULL_FIELDSET,
                follow: [
                    {
                        idField: `meeting_mediafile_ids`,
                        fieldset: [`meeting_id`, `mediafile_id`, `is_public`],
                        follow: [
                            {
                                idField: `mediafile_id`,
                                fieldset: [`title`, `filename`, `mimetype`, `filesize`, `is_directory`, `owner_id`]
                            }
                        ]
                    }
                ]
            }
        ]
    },
    subscriptionName: GRUENE_CUSTOM_PAGES_SUBSCRIPTION
});

export const GRUENE_CUSTOM_PAGE_FILES_SUBSCRIPTION = `gruene_custom_page_files`;

/**
 * All files of a meeting that the operator can see, for the file selection of
 * the editor. Only for people who manage pages.
 */
export const getGrueneCustomPageFilesSubscriptionConfig: SubscriptionConfigGenerator = (id: Id) => ({
    modelRequest: {
        viewModelCtor: ViewMeeting,
        ids: [id],
        follow: [
            {
                idField: `meeting_mediafile_ids`,
                fieldset: [`meeting_id`, `mediafile_id`, `is_public`],
                follow: [
                    {
                        idField: `mediafile_id`,
                        fieldset: [`title`, `filename`, `mimetype`, `filesize`, `is_directory`, `owner_id`, `parent_id`]
                    }
                ]
            }
        ]
    },
    subscriptionName: GRUENE_CUSTOM_PAGE_FILES_SUBSCRIPTION
});
