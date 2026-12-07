// GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
import { inject, Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import type { GrueneSherpaCommitteeSyncResult } from '@app/gateways/presenter/gruene-sherpa-presenter.service';

import { Action, ActionService } from '../../actions';

const GRUENE_SHERPA_COMMITTEE_SYNC = `committee.gruene_sherpa_sync`;

export type GrueneSherpaCommitteeSyncResponse = GrueneSherpaCommitteeSyncResult & { id: Id };

@Service()
export class GrueneSherpaCommitteeService {
    private actions = inject(ActionService);

    /**
     * The synchronization of the committee admins with Sherpa. With roles, the
     * roles are stored first. Can be sent in one request together with other
     * actions (Action.from).
     */
    public syncAction(committeeId: Id, roles?: string[]): Action<GrueneSherpaCommitteeSyncResponse> {
        return this.actions.createFromArray<GrueneSherpaCommitteeSyncResponse>([
            {
                action: GRUENE_SHERPA_COMMITTEE_SYNC,
                data: [{ id: committeeId, ...(roles ? { gruene_sherpa_manager_roles: roles } : {}) }]
            }
        ]);
    }
}
