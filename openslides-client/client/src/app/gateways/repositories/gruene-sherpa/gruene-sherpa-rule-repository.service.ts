// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
import { Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaRule } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import { ViewGrueneSherpaRule } from '@app/site/pages/meetings/pages/participants/pages/gruene-sherpa/view-models/view-gruene-sherpa-rule';

import { Action } from '../../actions';
import { BaseMeetingRelatedRepository } from '../base-meeting-related-repository';
import { GrueneSherpaRuleAction } from './gruene-sherpa-rule.action';

export type GrueneSherpaRulePayload = Pick<GrueneSherpaRule, `name` | `conditions` | `group_ids`>;

/**
 * Changes of the rules of a meeting, sent together with the synchronization in
 * one request, so that both succeed or fail together.
 */
export interface GrueneSherpaRuleChanges {
    create: GrueneSherpaRulePayload[];
    update: (GrueneSherpaRulePayload & { id: Id })[];
    delete: Id[];
}

@Service()
export class GrueneSherpaRuleRepositoryService extends BaseMeetingRelatedRepository<
    ViewGrueneSherpaRule,
    GrueneSherpaRule
> {
    public baseModelCtor = GrueneSherpaRule;

    public getVerboseName = (plural?: boolean): string => (plural ? `Sherpa rules` : `Sherpa rule`);
    public getTitle = (viewModel: ViewGrueneSherpaRule): string => viewModel.name || ``;

    /**
     * Saves the changes of the rules. With sync, the participants are
     * synchronized in the same request. Without, they change with the next
     * synchronization (for example after a vote, during which no
     * synchronization is possible).
     */
    public async saveRules(
        changes: GrueneSherpaRuleChanges,
        sync: boolean,
        meetingId: Id | null = this.activeMeetingId
    ): Promise<void> {
        const actions: Action<any>[] = [];
        if (changes.delete.length) {
            actions.push(
                this.createAction(
                    GrueneSherpaRuleAction.DELETE,
                    changes.delete.map(id => ({ id }))
                )
            );
        }
        if (changes.update.length) {
            actions.push(this.createAction(GrueneSherpaRuleAction.UPDATE, changes.update));
        }
        if (changes.create.length) {
            actions.push(
                this.createAction(
                    GrueneSherpaRuleAction.CREATE,
                    changes.create.map(rule => ({ ...rule, meeting_id: meetingId }))
                )
            );
        }
        if (sync) {
            actions.push(this.createAction(GrueneSherpaRuleAction.SYNC, { id: meetingId }));
        }
        if (actions.length) {
            await Action.from(...actions).resolve();
        }
    }

    public async sync(meetingId: Id | null = this.activeMeetingId): Promise<void> {
        await this.createAction(GrueneSherpaRuleAction.SYNC, { id: meetingId }).resolve();
    }
}
