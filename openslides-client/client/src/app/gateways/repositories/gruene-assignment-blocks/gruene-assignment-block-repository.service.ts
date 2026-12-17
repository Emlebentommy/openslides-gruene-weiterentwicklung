// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { Identifiable } from '@app/domain/interfaces';
import { GrueneAssignmentBlock } from '@app/domain/models/gruene-assignment-blocks/gruene-assignment-block';
import { ViewGrueneAssignmentBlock } from '@app/site/pages/meetings/pages/assignments/modules/gruene-assignment-blocks/view-models/view-gruene-assignment-block';

import { BaseMeetingRelatedRepository } from '../base-meeting-related-repository';
import { GrueneAssignmentBlockAction } from './gruene-assignment-block.action';

@Service()
export class GrueneAssignmentBlockRepositoryService extends BaseMeetingRelatedRepository<
    ViewGrueneAssignmentBlock,
    GrueneAssignmentBlock
> {
    public baseModelCtor = GrueneAssignmentBlock;

    public getVerboseName = (plural?: boolean): string => (plural ? `Election blocks` : `Election block`);
    public getTitle = (viewModel: ViewGrueneAssignmentBlock): string => viewModel.title;

    public async create(title: string, meetingId: Id | null = this.activeMeetingId): Promise<Identifiable> {
        const results = await this.createAction<Identifiable[]>(GrueneAssignmentBlockAction.CREATE, {
            title,
            meeting_id: meetingId
        }).resolve();
        return results![0];
    }

    public async rename(id: Id, title: string): Promise<void> {
        await this.createAction(GrueneAssignmentBlockAction.UPDATE, { id, title }).resolve();
    }

    /** Sets the elections of the block in their order. */
    public async setAssignments(id: Id, assignmentIds: Id[]): Promise<void> {
        await this.createAction(GrueneAssignmentBlockAction.UPDATE, { id, assignment_ids: assignmentIds }).resolve();
    }

    public async delete(id: Id): Promise<void> {
        await this.createAction(GrueneAssignmentBlockAction.DELETE, { id }).resolve();
    }
}
