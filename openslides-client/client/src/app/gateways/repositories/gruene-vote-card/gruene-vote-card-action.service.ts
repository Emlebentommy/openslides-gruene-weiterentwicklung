// GRUENE: Stimmkarte (Wunsch 8)
import { inject, Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';

import { ActionService } from '../../actions';

const GRUENE_VOTE_CARD_TRANSFER = `meeting_user.gruene_vote_card_transfer`;
const GRUENE_VOTE_CARD_REVOKE = `meeting_user.gruene_vote_card_revoke`;

@Service()
export class GrueneVoteCardActionService {
    private actions = inject(ActionService);

    /** On errors, the message is shown and the promise is rejected. */
    public async transfer(delegateId: Id, substituteId: Id): Promise<void> {
        await this.actions
            .createFromArray([
                { action: GRUENE_VOTE_CARD_TRANSFER, data: [{ id: delegateId, substitute_id: substituteId }] }
            ])
            .resolve();
    }

    /** On errors, the message is shown and the promise is rejected. */
    public async revoke(delegateId: Id): Promise<void> {
        await this.actions.createFromArray([{ action: GRUENE_VOTE_CARD_REVOKE, data: [{ id: delegateId }] }]).resolve();
    }
}
