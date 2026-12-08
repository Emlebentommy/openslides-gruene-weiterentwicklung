// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { BaseModel } from '../base/base-model';

/** Key of the Sherpa group "Alle Mitglieder der Gliederung". */
export const GRUENE_SHERPA_ALL_MEMBERS = `mitglieder`;

/**
 * Numbers of a synchronization, stored in meeting/gruene_sherpa_sync_result.
 */
export interface GrueneSherpaSyncResult {
    members: number;
    created: number;
    added: number;
    changed: number;
    removed: number;
    unchanged: number;
}

/**
 * A permission group ("Berechtigungsgruppe") of the Sherpa import of a
 * meeting: the members of a group of a unit in the member database Sherpa
 * get the groups of the meeting. The backend synchronizes the participants
 * (meeting.gruene_sherpa_sync).
 */
export class GrueneSherpaRule extends BaseModel<GrueneSherpaRule> {
    public static readonly COLLECTION = `gruene_sherpa_rule`;

    /** Key of the unit (Gliederung) in the Sherpa catalog. */
    public readonly unit!: string | null;
    /** Key of a group of the unit in the Sherpa catalog. */
    public readonly sherpa_group!: string | null;
    public readonly group_ids!: Id[]; // (group/gruene_sherpa_rule_ids)[];

    public constructor(input?: Partial<GrueneSherpaRule>) {
        super(GrueneSherpaRule.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof GrueneSherpaRule)[] = [
        `id`,
        `unit`,
        `sherpa_group`,
        `group_ids`,
        `meeting_id`
    ];
}
export interface GrueneSherpaRule extends HasMeetingId {}
