// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { Id } from '@app/domain/definitions/key-types';
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';
import { SubscriptionConfigGenerator } from '@app/domain/interfaces/subscription-config';

import { ViewMeeting } from '../../../../view-models/view-meeting';

export const GRUENE_SHERPA_SUBSCRIPTION = `gruene_sherpa`;

/**
 * The permission groups of the Sherpa import of a meeting, the time and
 * numbers of the last synchronization
 * and the groups. Only for people who manage participants.
 */
export const getGrueneSherpaSubscriptionConfig: SubscriptionConfigGenerator = (id: Id) => ({
    modelRequest: {
        viewModelCtor: ViewMeeting,
        ids: [id],
        fieldset: [
            `gruene_sherpa_synced_at`,
            `gruene_sherpa_sync_result`,
            `admin_group_id`,
            `anonymous_group_id`,
            `default_group_id`
        ],
        follow: [
            {
                idField: `gruene_sherpa_rule_ids`,
                fieldset: FULL_FIELDSET
            },
            {
                idField: `group_ids`,
                fieldset: [`name`, `weight`]
            }
        ]
    },
    subscriptionName: GRUENE_SHERPA_SUBSCRIPTION
});
