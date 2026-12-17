// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { GrueneAssignmentBlock } from '@app/domain/models/gruene-assignment-blocks/gruene-assignment-block';
import { BaseViewModel } from '@app/site/base/base-view-model';

import { HasMeeting } from '../../../../../view-models/has-meeting';
import { ViewAssignment } from '../../../view-models/view-assignment';
import { grueneSortBlockAssignments } from '../gruene-assignment-block-logic';

export class ViewGrueneAssignmentBlock extends BaseViewModel<GrueneAssignmentBlock> {
    public static readonly COLLECTION = GrueneAssignmentBlock.COLLECTION;

    public get gruene_assignment_block(): GrueneAssignmentBlock {
        return this._model;
    }

    /** The elections of the block in their order. */
    public get sortedAssignments(): ViewAssignment[] {
        return grueneSortBlockAssignments(this.assignments ?? []);
    }

    public override getDetailStateUrl(): string {
        return `/${this.meeting_id}/assignments/blocks/${this.id}`;
    }
}

interface IGrueneAssignmentBlockRelations extends HasMeeting {
    assignments: ViewAssignment[];
}

export interface ViewGrueneAssignmentBlock extends GrueneAssignmentBlock, IGrueneAssignmentBlockRelations {}
