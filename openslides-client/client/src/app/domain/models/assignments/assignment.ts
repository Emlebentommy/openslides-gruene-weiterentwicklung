import { Id } from '../../definitions/key-types';
import { HasAgendaItemId } from '../../interfaces/has-agenda-item-id';
import { HasAttachmentMeetingMediafileIds } from '../../interfaces/has-attachment-ids';
import { HasListOfSpeakersId } from '../../interfaces/has-list-of-speakers-id';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { HasPollIds } from '../../interfaces/has-poll-ids';
import { HasProjectionIds } from '../../interfaces/has-projectable-ids';
import { HasSequentialNumber } from '../../interfaces/has-sequential-number';
import { HasTagIds } from '../../interfaces/has-tag-ids';
import { BaseModel } from '../base/base-model';
import { AssignmentPhase } from './assignment-phase';

/**
 * Representation of an assignment.
 * @ignore
 */
export class Assignment extends BaseModel<Assignment> {
    public static COLLECTION = `assignment`;

    public title!: string;
    public description!: string;
    public open_posts!: number;
    public phase!: AssignmentPhase;
    public default_poll_description!: string;
    public number_poll_candidates!: boolean;

    public candidate_ids!: Id[]; // (assignment_candidate/assignment_id)[];
    // GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
    public gruene_assignment_block_id!: Id | null; // gruene_assignment_block/assignment_ids;
    public gruene_assignment_block_weight!: number | null;

    public history_entry_ids: Id[];

    public constructor(input?: any) {
        super(Assignment.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof Assignment)[] = [
        `id`,
        `title`,
        `description`,
        `open_posts`,
        `phase`,
        `default_poll_description`,
        `number_poll_candidates`,
        `sequential_number`,
        `candidate_ids`,
        `poll_ids`,
        `agenda_item_id`,
        `list_of_speakers_id`,
        `tag_ids`,
        `attachment_meeting_mediafile_ids`,
        `projection_ids`,
        `meeting_id`,
        `history_entry_ids`,
        `gruene_assignment_block_id`, // GRUENE: Wahlblöcke
        `gruene_assignment_block_weight` // GRUENE: Wahlblöcke
    ];
}
export interface Assignment
    extends
        HasMeetingId,
        HasProjectionIds,
        HasAttachmentMeetingMediafileIds,
        HasTagIds,
        HasAgendaItemId,
        HasListOfSpeakersId,
        HasSequentialNumber,
        HasPollIds {}
