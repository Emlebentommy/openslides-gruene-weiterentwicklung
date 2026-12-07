// GRUENE (Wunsch 1): Bewerbungen direkt in OpenSlides.
import { Id } from '@app/domain/definitions/key-types';
import { GrueneApplicationField } from '@app/domain/models/assignments/gruene-application';

import { ViewAssignment } from '../../view-models/view-assignment';
import { ViewAssignmentCandidate } from '../../view-models/view-assignment-candidate';

export interface GrueneApplicationFormDialogData {
    assignment: ViewAssignment;
    fields: GrueneApplicationField[];
    /**
     * The candidate whose application is edited. Empty for a new application
     * of the operator.
     */
    candidate?: ViewAssignmentCandidate;
    /**
     * Only if an election manager edits the application of someone else.
     */
    meetingUserId?: Id;
    /**
     * Name of the person, shown in the title.
     */
    name: string;
}

export interface GrueneApplicationViewDialogData {
    assignment: ViewAssignment;
    candidate: ViewAssignmentCandidate;
    fields: GrueneApplicationField[];
    /**
     * Called by the "Edit" button. Without it, the button is hidden.
     */
    edit?: () => void;
}

export interface GrueneApplicationFile {
    filename: string;
    /**
     * Content as base64, without the data URL prefix.
     */
    file: string;
}

/**
 * Payload of assignment_candidate.gruene_save_application. The texts replace
 * all texts of the application; files not mentioned stay, null removes one.
 */
export interface GrueneApplicationPayload {
    assignment_id: Id;
    meeting_user_id?: Id;
    application: Record<string, string>;
    files?: Record<string, GrueneApplicationFile | null>;
}

export const GRUENE_SAVE_APPLICATION_ACTION = `assignment_candidate.gruene_save_application`;
