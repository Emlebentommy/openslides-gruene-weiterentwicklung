// GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
import { inject, Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { User } from '@app/domain/models/users/user';

import { ActionService } from '../../actions';

const GRUENE_SHERPA_ACCOUNT = `user.gruene_sherpa_account`;

/** The account of a Sherpa member, as user.gruene_sherpa_account returns it. */
export type GrueneSherpaAccountResult = Pick<
    User,
    `id` | `username` | `first_name` | `last_name` | `email` | `member_number`
> & {
    /** Whether the account is new. */
    created: boolean;
};

@Service()
export class GrueneSherpaMemberService {
    private actions = inject(ActionService);

    /**
     * Returns the account of the member with this GrünesNetz name and creates
     * it if it does not exist yet. Does not add it to the meeting. On errors,
     * the message is shown and the promise is rejected.
     */
    public async account(meetingId: Id, gruenesNetzName: string): Promise<GrueneSherpaAccountResult | null> {
        const results = await this.actions
            .createFromArray<GrueneSherpaAccountResult>([
                {
                    action: GRUENE_SHERPA_ACCOUNT,
                    data: [{ meeting_id: meetingId, gruenes_netz_name: gruenesNetzName }]
                }
            ])
            .resolve();
        return Array.isArray(results) ? (results[0] ?? null) : null;
    }
}
