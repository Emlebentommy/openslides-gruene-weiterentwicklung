// GRUENE: Redeboxen (Weiterentwicklungen II)
import { Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { BaseModel } from '../base/base-model';

/** The boxes. Without quoted speech boxes, all entries are in the open box. */
export type GrueneSpeechBox = `open` | `women`;

export const GRUENE_SPEECH_BOX_OPEN: GrueneSpeechBox = `open`;
export const GRUENE_SPEECH_BOX_WOMEN: GrueneSpeechBox = `women`;

/**
 * An entry in the speech box of a list of speakers: the participant wants to
 * speak. Those who manage the list of speakers draw from the speech box at
 * random (list_of_speakers.gruene_draw_speech_box), the drawn participants go
 * on the list of speakers.
 *
 * Only those who manage the list of speakers and the participant see
 * meeting_user_id and created. Everybody else who sees the list of speakers
 * only sees how many entries each box has.
 */
export class GrueneSpeechBoxEntry extends BaseModel<GrueneSpeechBoxEntry> {
    public static readonly COLLECTION = `gruene_speech_box_entry`;

    public readonly box!: GrueneSpeechBox;
    /** Time when the participant went into the box, in seconds. */
    public readonly created!: number;
    public readonly list_of_speakers_id!: Id; // list_of_speakers/gruene_speech_box_entry_ids;
    public readonly meeting_user_id!: Id; // meeting_user/gruene_speech_box_entry_ids;

    public constructor(input?: Partial<GrueneSpeechBoxEntry>) {
        super(GrueneSpeechBoxEntry.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof GrueneSpeechBoxEntry)[] = [
        `id`,
        `box`,
        `created`,
        `list_of_speakers_id`,
        `meeting_user_id`,
        `meeting_id`
    ];
}
export interface GrueneSpeechBoxEntry extends HasMeetingId {}
