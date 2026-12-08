import { Fqid, Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { HasProjectionIds } from '../../interfaces/has-projectable-ids';
import { HasSequentialNumber } from '../../interfaces/has-sequential-number';
import { BaseModel } from '../base/base-model';

/**
 * Representations of agenda Item
 * @ignore
 */
export class ListOfSpeakers extends BaseModel<ListOfSpeakers> {
    public static COLLECTION = `list_of_speakers`;

    public closed!: boolean;

    public moderator_notes: string;

    public content_object_id!: Fqid; // */list_of_speakers_id;
    public speaker_ids!: Id[]; // (speaker/list_of_speakers_id)[];

    public structure_level_list_of_speakers_ids: Id[]; // (structure_level_list_of_speakers/list_of_speakers_id)[];

    // GRUENE: Redeboxen (Weiterentwicklungen II)
    public gruene_speech_box_entry_ids!: Id[]; // (gruene_speech_box_entry/list_of_speakers_id)[];
    /** With quoted speech boxes, whether the next draw begins with the box for women. */
    public gruene_speech_box_women_next!: boolean;

    public constructor(input?: any) {
        super(ListOfSpeakers.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof ListOfSpeakers)[] = [
        `id`,
        `closed`,
        `sequential_number`,
        `moderator_notes`,
        `content_object_id`,
        `speaker_ids`,
        `structure_level_list_of_speakers_ids`,
        `gruene_speech_box_entry_ids`, // GRUENE: Redeboxen
        `gruene_speech_box_women_next`, // GRUENE: Redeboxen
        `projection_ids`,
        `meeting_id`
    ];
}
export interface ListOfSpeakers extends HasMeetingId, HasProjectionIds, HasSequentialNumber {}
