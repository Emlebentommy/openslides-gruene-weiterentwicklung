// GRUENE: KI-Schnittstelle (Wunsch 13)
import { Id } from '@app/domain/definitions/key-types';
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';
import { SubscriptionConfig, SubscriptionConfigGenerator } from '@app/domain/interfaces/subscription-config';
import { ViewUser } from '@app/site/pages/meetings/view-models/view-user';

import { ORGANIZATION_ID } from '../../services/organization.service';
import { ViewOrganization } from '../../view-models/view-organization';

export const GRUENE_AI_SUBSCRIPTION = `gruene_ai`;
export const GRUENE_AI_USERS_SUBSCRIPTION = `gruene_ai_users`;

/** The switch and all AI accesses. Only superadmins can see them. */
export const getGrueneAiSubscriptionConfig: SubscriptionConfigGenerator = () => ({
    modelRequest: {
        viewModelCtor: ViewOrganization,
        ids: [ORGANIZATION_ID],
        fieldset: [`gruene_ai_enabled`],
        follow: [{ idField: `gruene_ai_access_ids`, fieldset: FULL_FIELDSET }]
    },
    subscriptionName: GRUENE_AI_SUBSCRIPTION
});

/** The names of the people of the AI accesses (user_id is no relation). */
export const getGrueneAiUsersSubscriptionConfig = (ids: Id[]): SubscriptionConfig<ViewUser> => ({
    modelRequest: {
        viewModelCtor: ViewUser,
        ids,
        fieldset: [
            `username`,
            `title`,
            `first_name`,
            `last_name`,
            `pronoun`,
            `is_active`,
            `organization_management_level`
        ]
    },
    subscriptionName: GRUENE_AI_USERS_SUBSCRIPTION
});
