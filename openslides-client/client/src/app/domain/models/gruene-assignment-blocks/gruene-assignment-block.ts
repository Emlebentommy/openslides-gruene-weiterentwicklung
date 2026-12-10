// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { BaseModel } from '../base/base-model';

/**
 * An election block: several elections of a meeting, e.g. "Wahl
 * Landesvorstand". The order of the elections in the block is
 * assignment/gruene_assignment_block_weight.
 */
export class GrueneAssignmentBlock extends BaseModel<GrueneAssignmentBlock> {
    public static readonly COLLECTION = `gruene_assignment_block`;

    public readonly title!: string;
    public readonly assignment_ids!: Id[]; // (assignment/gruene_assignment_block_id)[];

    public constructor(input?: Partial<GrueneAssignmentBlock>) {
        super(GrueneAssignmentBlock.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof GrueneAssignmentBlock)[] = [
        `id`,
        `title`,
        `assignment_ids`,
        `meeting_id`
    ];
}
export interface GrueneAssignmentBlock extends HasMeetingId {}
