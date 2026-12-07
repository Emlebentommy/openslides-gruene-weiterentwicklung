// GRUENE (Wunsch 1): Bewerbungen in der Detailansicht einer Wahl laden.
import { FULL_FIELDSET } from '@app/domain/fieldsets/misc';

/**
 * Fields of a candidate with the application. The autoupdate service sends
 * gruene_application_private only to election managers and the candidate.
 */
export const GRUENE_APPLICATION_CANDIDATE_FIELDS = [
    `gruene_application`,
    `gruene_application_private`,
    `gruene_application_submitted_at`,
    `gruene_application_updated_at`,
    `gruene_application_meeting_mediafile_ids`
];

/**
 * The files of an application with their mediafiles. Only files that the
 * operator may see arrive.
 */
export const GRUENE_APPLICATION_FILES_FOLLOW = {
    idField: `gruene_application_meeting_mediafile_ids`,
    fieldset: FULL_FIELDSET,
    follow: [{ idField: `mediafile_id`, fieldset: FULL_FIELDSET }]
};
