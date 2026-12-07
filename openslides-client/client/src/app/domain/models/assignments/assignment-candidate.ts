import { Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { BaseModel } from '../base/base-model';
import { GrueneApplicationValues } from './gruene-application';

/**
 * Content of the 'assignment_related_users' property.
 */
export class AssignmentCandidate extends BaseModel<AssignmentCandidate> {
    public static COLLECTION = `assignment_candidate`;

    public weight!: number;

    public assignment_id!: Id; // assignment/candidate_ids;
    public meeting_user_id!: Id; // meeting_user/assignment_candidate_ids;

    // GRUENE: Bewerbungen (Wunsch 1). Private texts only for election managers
    // and the candidate.
    public gruene_application?: GrueneApplicationValues;
    public gruene_application_private?: GrueneApplicationValues;
    public gruene_application_submitted_at?: number;
    public gruene_application_updated_at?: number;
    public gruene_application_meeting_mediafile_ids?: Id[]; // meeting_mediafile/gruene_application_candidate_id;

    public constructor(input?: any) {
        super(AssignmentCandidate.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof AssignmentCandidate)[] = [
        `id`,
        `weight`,
        `assignment_id`,
        `meeting_user_id`,
        `meeting_id`,
        `gruene_application`, // GRUENE: Wunsch 1
        `gruene_application_private`,
        `gruene_application_submitted_at`,
        `gruene_application_updated_at`,
        `gruene_application_meeting_mediafile_ids`
    ];
}
export interface AssignmentCandidate extends HasMeetingId {}
