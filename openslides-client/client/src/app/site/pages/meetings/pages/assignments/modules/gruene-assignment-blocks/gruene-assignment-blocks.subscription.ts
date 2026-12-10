// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { Id } from '@app/domain/definitions/key-types';
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';
import { MeetingUserFieldsets } from '@app/domain/fieldsets/user';
import { SubscriptionConfigGenerator } from '@app/domain/interfaces/subscription-config';

import { ViewMeeting } from '../../../../view-models/view-meeting';

export const GRUENE_ASSIGNMENT_BLOCKS_SUBSCRIPTION = `gruene_assignment_blocks`;

/**
 * The election blocks of a meeting and all elections with their candidates,
 * for the pages of the blocks and to put elections into a block.
 */
export const getGrueneAssignmentBlocksSubscriptionConfig: SubscriptionConfigGenerator = (id: Id) => ({
    modelRequest: {
        viewModelCtor: ViewMeeting,
        ids: [id],
        follow: [
            { idField: `gruene_assignment_block_ids`, fieldset: FULL_FIELDSET },
            {
                idField: `assignment_ids`,
                fieldset: [
                    `title`,
                    `phase`,
                    `open_posts`,
                    `sequential_number`,
                    `meeting_id`,
                    `candidate_ids`,
                    `gruene_assignment_block_id`,
                    `gruene_assignment_block_weight`
                ],
                follow: [
                    {
                        idField: `candidate_ids`,
                        fieldset: [`weight`, `assignment_id`, `meeting_user_id`, `gruene_application_submitted_at`],
                        follow: [{ idField: `meeting_user_id`, ...MeetingUserFieldsets.FullNameSubscription }]
                    }
                ]
            }
        ]
    },
    subscriptionName: GRUENE_ASSIGNMENT_BLOCKS_SUBSCRIPTION
});
