// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
import { Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { BaseModel } from '../base/base-model';

export type GrueneSherpaConditionType = `gender` | `unit` | `role`;

/**
 * A member meets a condition if the member has any of its values. The values
 * are keys from the Sherpa catalog.
 */
export interface GrueneSherpaCondition {
    type: GrueneSherpaConditionType;
    values: string[];
}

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
 * A rule of a meeting: members of the member database Sherpa who meet all
 * conditions get the groups of the rule. The backend synchronizes the
 * participants (meeting.gruene_sherpa_sync).
 */
export class GrueneSherpaRule extends BaseModel<GrueneSherpaRule> {
    public static readonly COLLECTION = `gruene_sherpa_rule`;

    public readonly name!: string | null;
    public readonly conditions!: GrueneSherpaCondition[] | null;
    public readonly group_ids!: Id[]; // (group/gruene_sherpa_rule_ids)[];

    public constructor(input?: Partial<GrueneSherpaRule>) {
        super(GrueneSherpaRule.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof GrueneSherpaRule)[] = [
        `id`,
        `name`,
        `conditions`,
        `group_ids`,
        `meeting_id`
    ];
}
export interface GrueneSherpaRule extends HasMeetingId {}
